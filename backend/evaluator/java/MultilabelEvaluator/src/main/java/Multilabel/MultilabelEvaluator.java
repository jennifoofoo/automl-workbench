package Multilabel;

import ai.libs.jaicore.components.api.IComponentInstance;
import ai.libs.jaicore.components.serialization.ComponentSerialization;
import ai.libs.jaicore.ml.classification.multilabel.dataset.IMekaInstances;
import ai.libs.jaicore.ml.classification.multilabel.dataset.MekaInstances;
import ai.libs.jaicore.ml.core.filter.SplitterUtil;
import com.google.protobuf.ByteString;
import de.lrz.gitlab.automl.*;
import meka.core.MLUtils;
import org.api4.java.ai.ml.core.dataset.supervised.ILabeledDataset;
import org.api4.java.ai.ml.core.evaluation.execution.LearnerExecutionFailedException;
import org.api4.java.ai.ml.core.evaluation.execution.LearnerExecutionInterruptedException;
import weka.core.Instances;

import java.io.File;
import java.io.FileReader;
import java.io.IOException;
import java.nio.file.*;
import java.util.*;

import ai.libs.jaicore.components.api.IComponentRepository;

import static Multilabel.EvaluatorServicer.communicateToUser;


public class MultilabelEvaluator {
    //debug = true causes crash when setting config
    public static boolean debug = false;
    private float trainTestSplitShare = -1f;
    private Label label;
    private ArrayList<String> optimizationFunctions;
    private Set<String> labels;
    private List<ILabeledDataset<?>> trainTestSplit;
    public final String pathToSearchspace = "../../../../" + "db/data/multi_label_classification/meka/mlplan-meka.json";
    private final SearchSpaceHandler searchSpaceHandler = new SearchSpaceHandler(pathToSearchspace);
    private String pathToDataSet ="../../../../db/data/multi_label_classification/dataset/flags.arff";
    private final String pathToDefaultDataSet ="../../../../db/data/multi_label_classification/dataset/flags.arff";
    private final String pathToStoreUploadedDataSet="../../../../backend/evaluator/java/MultilabelEvaluator/src/main/java/Multilabel/";
    private IComponentRepository components;
    private long startTime;
    private final static String TRAINTESTSPLITPARAMETERNAME = "train-test-split";
    private final static String OPTFUNPARAMETERNAME = "optimization functions";
    private final static String LABELPARAMETERNAME = "label";
    private final static String DATAUPLOADPARAMETERNAME = "upload data set";


    public MultilabelEvaluator() {
        this.optimizationFunctions = new ArrayList<>();
        try {
            this.components = searchSpaceHandler.getIComponentRepository();
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }
    /**
     * @param parameter parameter whose value changed
     * @throws Exception if the parameters are not in scope or undefined with an error message.
     * works with the name of the parameter.
     */

    public void changeParameter(ConfigurableParameter parameter) throws  Exception{
        switch (parameter.getName()) {
            case TRAINTESTSPLITPARAMETERNAME: {
                if (parameter.hasDoubleVal()) {
                    if (parameter.getDoubleVal() >= 0.0 && parameter.getDoubleVal() <= 1.0) {
                        this.trainTestSplitShare = (float) parameter.getDoubleVal();
                    } else throw new Exception("train-test-split out of bounds");
                }
                if(this.trainTestSplitShare > 0) {
                    try{
                        this.trainTestSplit = readAndSplitDataSet(trainTestSplitShare);
                    } catch (Exception e){
                        throw new Exception("There was a problem during the preparation of the data set:\n"+e.getMessage());
                    }
                }
                break;
            }

            case OPTFUNPARAMETERNAME: {
                if (parameter.hasSubSet())
                    this.optimizationFunctions = new ArrayList<>(parameter.getSubSet().getElementList());
                else this.optimizationFunctions.clear();
                break;
            }

            case LABELPARAMETERNAME : {
                if (parameter.hasStringval()) {
                    this.label = Label.newBuilder().setNameOfLabel(parameter.getStringval()).build();
                } else this.label = null;
                break;
            }

            default : throw new Exception("unknown parameter");
        }
    }

    public void saveDataSet(String fileName, ByteString fileData) throws Exception {
            if(!(fileName.endsWith(".arff"))){
                throw new Exception("the uploaded file needs to be in .arff format");
            }
            //deleting the old uploaded file
            if(!pathToDataSet.equals(pathToDefaultDataSet)){
                Path path = Paths.get(pathToDataSet);
                try {
                    Files.delete(path);
                } catch (NoSuchFileException x) {
                    System.err.format("error deleting the old data set: %s%n", x);
                } catch (IOException x) {
                    System.err.format("deleteFile error: %s%n", x);
                }
            }
            this.pathToDataSet = pathToStoreUploadedDataSet+fileName;
            Path file = Paths.get(pathToDataSet);
            //create the new file
            try {
                Files.createFile(file);
            } catch (FileAlreadyExistsException x) {
                System.err.format("file named %s" +
                        " already exists%n", file);
            } catch (IOException x) {
                // Some other sort of failure, such as permissions.
                System.err.format("createFile error: %s%n", x);
            }
            Files.write(file, fileData.toByteArray());
            if(this.trainTestSplitShare > 0) {
                try{
                    this.trainTestSplit = readAndSplitDataSet(trainTestSplitShare);
                } catch (Exception e){
                    throw new Exception("There was a problem during the preparation of the data set:\n"+e.getMessage());
                }
            }
            Runtime.getRuntime().addShutdownHook(new Thread() {
                public void run() {
                    if(!pathToDataSet.equals(pathToDefaultDataSet)){
                        Path path = Paths.get(pathToDataSet);
                        //if the file still exists
                        //delete the File
                        try {
                            Files.delete(path);
                        } catch (NoSuchFileException x) {
                            communicateToUser(fileName+" had already been deleted at shutdown");
                        } catch (IOException x) {
                            communicateToUser(fileName+" was not deleted at shutdown");
                        }
                    }

                }
            });
    }

    public EvaluationReport getEvaluationReport(Candidates request) {
        ArrayList<EvaluationData> evaluationData = new ArrayList<>();
        this.startTime = System.currentTimeMillis();
        for(Candidate candidate: request.getCandidateList()){
            EvaluationData evaluation = getEvaluationOneSplit(candidate);
            evaluationData.add(evaluation);
            long time = System.currentTimeMillis();
            long duration = time-startTime;
            double run_id = request.getRunId();
            MongoConnector.insert(run_id,candidate, evaluation, this.startTime, duration, time);
        }
        return EvaluationReport.newBuilder()
                .addAllReport(evaluationData)
                .build();
    }

    private IComponentInstance getComponent(Candidate candidate) throws IOException {
        return new IComponentDeserialiserMultiLabel(components).readFromJson(candidate.getComponentDescription());
    }

    private EvaluationData getEvaluationOneSplit(Candidate candidate) {
        System.out.println("constructing");
        System.out.println(candidate.getId());
        EvaluationData evaluationData;
            try {
                MultilabelClassifier classifier = new MultilabelClassifier(getComponent(candidate),
                        candidate.getShareOfTrainingInstances(), trainTestSplit.get(0));
                communicateToUser("Current Candidate with ID " + candidate.getId());

                try {
                    classifier.train();
                    evaluationData = EvaluationData.newBuilder()
                            .setEvaluationStatus(EvaluationData.status.SUCCESSFUL)
                            .setCandidate(candidate)
                            .setId(candidate.getId())
                            .addAllFunction(classifier.getScores())
                            .build();
                    return evaluationData;


                } catch (LearnerExecutionFailedException e) {
                    evaluationData = EvaluationData.newBuilder()
                            .setEvaluationStatus(EvaluationData.status.CRASH_ONFIT)
                            .build();
                    return evaluationData;
                } catch (LearnerExecutionInterruptedException e) {
                    evaluationData = EvaluationData.newBuilder()
                            .setEvaluationStatus(EvaluationData.status.TIMEOUT)
                            .build();
                    return evaluationData;
                }
            } catch (Exception e) {
                e.printStackTrace();
                evaluationData = EvaluationData.newBuilder()
                        .setEvaluationStatus(EvaluationData.status.CRASH_ONCONSTRUCTION)
                        .setErrorDescription(e.getMessage())
                        .build();
                return evaluationData;
            }
    }
    public ConfigOptions getConfigOptions(){
        try{
            ArrayList<ConfigurableParameter> parameterList = new ArrayList<>();

            //train-test-split
            ConfigurableParameter.Builder parameterBuilder = ConfigurableParameter.newBuilder()
                    .setName(TRAINTESTSPLITPARAMETERNAME)
                    .setMin(NumericalValue.newBuilder().setDoubleValue(0.0))
                    .setMax(NumericalValue.newBuilder().setDoubleValue(1.0))
                    .setParamType(ConfigurableParameter.type.DOUBLE);

            if(this.trainTestSplitShare >= 0) parameterBuilder.setDoubleVal(trainTestSplitShare);
            else parameterBuilder.setNonSetParameter(emptyMessage.newBuilder().build());
            parameterList.add(parameterBuilder.build());

            //label parameter
            parameterBuilder = ConfigurableParameter.newBuilder()
                    .setName(LABELPARAMETERNAME)
                    .setParamType(ConfigurableParameter.type.CATEGORICAL)
                    .setCatDomain(CategoricalDomain.newBuilder()
                            .addAllCatValues(getLabelNames())
                            .build());

            if(this.label != null) parameterBuilder.setStringval(label.getNameOfLabel());
            else parameterBuilder.setNonSetParameter(emptyMessage.newBuilder().build());
            parameterList.add(parameterBuilder.build());

            //optimization function parameter
            parameterBuilder = ConfigurableParameter.newBuilder()
                    .setName(OPTFUNPARAMETERNAME)
                    .setParamType(ConfigurableParameter.type.SUBSET)
                    .setCatDomain(CategoricalDomain.newBuilder()
                            .addCatValues("f1MacroAverageLoss")
                            .addCatValues("rankLoss")
                            .addCatValues("exactMatchLoss")
                            .build());

            if(this.optimizationFunctions != null && !this.optimizationFunctions.isEmpty()){
                parameterBuilder.setSubSet(SubSet.newBuilder().addAllElement(this.optimizationFunctions).build())
                        .build();
            } else parameterBuilder.setNonSetParameter(emptyMessage.newBuilder().build());
            parameterList.add(parameterBuilder.build());

            //data-set-upload
            parameterBuilder = ConfigurableParameter.newBuilder()
                    .setName(DATAUPLOADPARAMETERNAME)
                    .setParamType(ConfigurableParameter.type.UPLOAD)
                    .setAcceptedFileTypes(".arff");

            if(this.pathToDataSet.equals(pathToDefaultDataSet)) {
                parameterBuilder.setStringval("default data set");
            }
            else {
                parameterBuilder.setStringval(pathToDataSet.substring(this.pathToStoreUploadedDataSet.length()));
            }
            parameterList.add(parameterBuilder.build());

            return ConfigOptions.newBuilder()
                    .addAllParameters(parameterList)
                    .build();

        } catch (IOException e){
            return ConfigOptions.newBuilder()
                    .addParameters(ConfigurableParameter.newBuilder()
                            .setName(LABELPARAMETERNAME)
                            .setCatDomain(CategoricalDomain.newBuilder().addCatValues("IO Exception, could not access searchspace"))
                            .build())
                    .build();
        }
    }


    public void resetConfig() {
        this.trainTestSplitShare = -1;
        this.optimizationFunctions.clear();
        this.label = null;
    }
    public Set<String> getLabelNames() throws IOException {
        /*
        if (this.labels==null){
            String path = this.pathToSearchspace;
            if(!debug) path = "../../../../"+path;
            this.components = new ComponentSerialization().deserializeRepository(new File(path));
            this.labels = this.components.stream()
                    .filter(y -> y.getProvidedInterfaces().contains("MLClassifier"))
                    .flatMap(x -> x.getProvidedInterfaces().stream())
                    .collect(Collectors.toSet());
        }
        return this.labels;

         */
        return this.searchSpaceHandler.labels;
    }

    public void setLabel(Label request) {
        this.label = request;
    }

    public Label getLabel() {
        return label;
    }

    public ArrayList<String> getSearchSpace(){
        return this.searchSpaceHandler.searchSpace;
    }
    private List<ILabeledDataset<?>> readAndSplitDataSet(float shareOfTrainingInstances) throws Exception {
        return readAndSplitDefaultDataSet(shareOfTrainingInstances);
    }
    private List<ILabeledDataset<?>> readAndSplitDefaultDataSet(float relativeTrainSize) throws Exception {
        if(debug) this.pathToDataSet =  pathToDataSet.substring(12);
        File datasetFile = new File(this.pathToDataSet);
        Instances wekaData = new Instances(new FileReader(datasetFile));

        MLUtils.prepareData(wekaData);
        IMekaInstances dataset = new MekaInstances(wekaData);
        return SplitterUtil.getSimpleTrainTestSplit(dataset, new Random(30), relativeTrainSize);
    }

}