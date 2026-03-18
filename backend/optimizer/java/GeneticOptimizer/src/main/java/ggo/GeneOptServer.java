package ggo;

import java.io.IOException;
import java.net.ServerSocket;
import java.util.ArrayList;
import java.util.List;


import com.google.protobuf.ProtocolStringList;
import org.example.GeneOptStarter;
import org.example.GeneticOptimizer;
import org.json.JSONObject;

import de.lrz.gitlab.automl.*;
import de.lrz.gitlab.automl.FrontendGrpc.FrontendBlockingStub;
import de.lrz.gitlab.automl.OptimizerGrpc.OptimizerImplBase;
import de.lrz.gitlab.automl.PortSignIn.ComponentClass;
import io.grpc.ManagedChannel;
import io.grpc.ManagedChannelBuilder;
import io.grpc.Server;
import io.grpc.ServerBuilder;
import io.grpc.stub.StreamObserver;
/**
 * A server for the Genetic Optimizer module
 */
public class GeneOptServer {

    public String flaskServerPort = "localhost:50050";

    /**
     * A java class that handles all remote procedure calls for this Genetic Optimizer
     * 
     * requestCandidates() delivers the requested number of Candidates for Evaluation by the Evaluator module,
     * until it runs out of Generations or until it is no longer called.
     * Subsequent generations of Candidates will be optimized based on the Evaluator's evaluations
     * 
     * getOptimizerConfig() delivers the Genetic Optimizer's current configuration
     * 
     * setOptimizerConfig() sets the Genetic Optimizer's configuration according to the given parameter values
     */
    private static class GeneOptService extends OptimizerImplBase {
        
        private boolean isFirstRun = true;
        private int numberOfCandidates;
        private List<String> searchSpace;
        private String label;
        private String optimizationFunctionName;
        private EvaluationReport evaluationReport;
        private GeneticOptimizer geneticOptimizer;
        private GeneOptStarter starter = new GeneOptStarter();
        private List<String> candidateDescriptions;
        private final int UNSETPARAMETERVALUE = -1;


        private int currentPopulation = UNSETPARAMETERVALUE;
        private double currentCrossover = UNSETPARAMETERVALUE;
        private int currentElitism = UNSETPARAMETERVALUE;
        private int currentMaxDepth = UNSETPARAMETERVALUE;
        private int currentGenerations = UNSETPARAMETERVALUE;
        private int currentTournament = UNSETPARAMETERVALUE;

        private int currentGroupId = 0;
        private int previousGroupId = 0;
        private int previousNumberOfCandidates = 0;

        
        /**
         * the requestCandidates() remote procedure call for this Optimizerservice
         */
        @Override
        public void requestCandidates(CandidateRequest request, StreamObserver<Candidates> responseObserver) {
            responseObserver.onNext(getCandidates(request));
            responseObserver.onCompleted();
        }
        
        /**
         * the getOptimizerConfig() remote procedure call for this Optimizerservice
         * Returns the Configuration Options of the Genetic Optimizer, whose parameters include 
         * Population Size, Crossover Size, Elitism Size, Max Depth, Number of Generations, and Tournament Size
         */
        @Override
        public void getOptimizerConfig(emptyMessage request, StreamObserver<ConfigOptions> responseObserver) {
            responseObserver.onNext(getOptConfig());
            responseObserver.onCompleted();
        }

        @Override
        public void resetOptimizerConfig(emptyMessage request, StreamObserver<ConfigOptions> responseObserver){
            resetConfig();
            responseObserver.onNext(getOptConfig());
            responseObserver.onCompleted();
        }

        /**
         * the setOptimizerConfig() remote procedure call for this Optimizerservice
         * sets a new Configuartion for the Genetic Optimizer, whose parameters include 
         * Population Size, Crossover Size, Elitism Size, Max Depth, Number of Generations, and Tournament Size
         * returns a SuccessReport
         */
        @Override
        public void setOptimizerConfig(ConfigurableParameter request, StreamObserver<SuccessReport> responseObserver) {
            responseObserver.onNext(setOptConfig(request));
            responseObserver.onCompleted();
        }

        /**
         * the setUp() remote procedure call for this Optimizerservice
         * sets the label, optimization function and searchspace.
         * returns a SuccessReport
         */
        @Override
        public void setUp(SetUpRequest request, StreamObserver<SuccessReport> responseObserver) {
            responseObserver.onNext(setUp(request));
            responseObserver.onCompleted();
        }
        /*
        public void setOptimizerConfig
            responseObserver.onNext(setOptConfig(request));
            responseObserver.onCompleted();
        }

         */
        
        /**
         * Runs the Genetic Optimizer to continuously generate Groups of Component Instances according to the specifications given by the CandidateRequest.
         * The Component Instances are each given a unique ID and returned as Candidates
         * 
         * from the second generation of Candidates onwards, the Genetic Optimizer will factor in the Evaluator module's evaluations of the previous generation of Candidates
         * 
         * @param candidateRequest, which includes the number of candidates that where requested,
         * a path that describes where to find the searchspace for component generation, a label to specify which type of components should be build,
         * the name of the function that should be used to optimize following generations of candidates,
         * and from the second run onwards a report showing how the previous batch of candidates were evaluated
         * @return a list of Candidates, which each contain a ComponentInstance and an unique ID
         */
        private Candidates getCandidates(CandidateRequest candidateRequest) {
            numberOfCandidates = candidateRequest.getNumberOfCandidates();

            List<Double> fitnessValues = new ArrayList<>();

            //if there is an evaluationreport, its not the first run -> no setup
            if (candidateRequest.hasEvaluationReport()) {
                evaluationReport = candidateRequest.getEvaluationReport();
                if (evaluationReport.getReportCount() != previousNumberOfCandidates) {
                    System.out.println("incorrect number of evaluations");
                }

                for (int i = 0; i < previousNumberOfCandidates; i++) {
                    List<Function> functions = getFunctionsById(evaluationReport, previousGroupId, i);
                    // convert fitness to minimized value
                    fitnessValues.add(getValueForFitness(functions) * -1);
                    previousGroupId++;
                }
            }
            //setup necessary
            else {
                System.out.println("must be first run");
                isFirstRun = false;
                /*

                searchSpace = candidateRequest.getSearchSpace().getComponentsList();
                label = candidateRequest.getLabel().getNameOfLabel();
                optimizationFunctionName = candidateRequest.getFunctions().getOptimizationFunctions(0);

                try {
                    currentGroupId = 0;
                    previousGroupId = 0;
                    previousNumberOfCandidates = 0;
                    geneticOptimizer = starter.setUp(label, searchSpace,
                            currentPopulation, currentCrossover, currentElitism,
                            currentGenerations, currentMaxDepth, currentTournament);
                    isFirstRun = false;
                } catch (IOException e) {
                    e.printStackTrace();
                }

                 */
            }


            try {
                candidateDescriptions = geneticOptimizer.run(numberOfCandidates, label, searchSpace,
                        optimizationFunctionName, fitnessValues);
            } catch (InterruptedException e) {
                e.printStackTrace();
            }
            if (candidateDescriptions.size() != numberOfCandidates) {
                System.out.println("incorrect number of candidates");
            }
            previousNumberOfCandidates = candidateDescriptions.size();

            Candidates.Builder candidateBuilder = Candidates.newBuilder();
            for (int i = 0; i < candidateDescriptions.size(); i++) {
                candidateBuilder.addCandidate(
                        Candidate.newBuilder()
                                .setComponentDescription(cleanJsonComponent(candidateDescriptions.get(i)))
                                .setId(currentGroupId)
                                .build());
                currentGroupId++;
            }
            return candidateBuilder.build();
        }
       
        /**
         * Searches an EvaluationReport for a list of functions that matches the target candidate's ID
         * @param report an EvaluationReport, which is a list of EvaluationData objects which each have a unique ID and 
         * a list of functions that reveal how well the candidate associated with the ID did during Evaluation
         * @param targetId an ID associated with the evaluation results for a Candidate that was previously generated by this optimizer
         * @param likelyIndex an estimated index for the target EvaluationData object
         * @return a list of Functions or an empty List, if there was no match found for the ID
         */
        private List<Function> getFunctionsById(EvaluationReport report, int targetId, int likelyIndex) {
            //In most cases the evaluation report contains a complete and sorted list for all IDs of that batch,
            //and the target list will be at an index matching the likelyIndex
            if (likelyIndex<previousNumberOfCandidates){
                if (report.getReport(likelyIndex).getId() == targetId) {
                    return report.getReport(likelyIndex).getFunctionList();
                } 
            }
            //if the above fails, do a linear search over the whole report list and try to find a match for the ID
            for (int i = 0; i < report.getReportCount(); i++) {
                if (report.getReport(i).getId() == targetId) {
                    return report.getReport(i).getFunctionList();
                }
            } 
            //if there is no report to match this ID, return an empty list in its place
            return new ArrayList <>();
        }
        
        /**
         * searches a list of functions for the value that is associated with the Evaluator parameter optimizationFunction
         * @param functions the list of functions to search
         * @return the value matching the optimizationFunction by name, or 0 if the required Function or Value is not present in the input list
         * 
         */
        private double getValueForFitness(List<Function> functions) {
            for (int i = 0; i < functions.size(); i++) {
                String nameOfThisFunction = functions.get(i).getName();
                if (nameOfThisFunction.equals(optimizationFunctionName)) {
                    return functions.get(i).getResult();
                }
            }
            return 0.0;
        }
        
        /**
         * Converts the input Json String to a Json Format that is compatible with the Evaluator Module
         * @param componentInstance a Json String descriping a component instance, as generated by the Genetic Optimizer
         * @return the adjusted Json String
         * 
        */
        private String cleanJsonComponent(String componentInstance) {
            // Function to adjust the componentInstances to projects json format

            String componentInstanceString = "ComponentInstance";

            // Changing plural to singular
            String requiredInterface = componentInstance.replace("requiredInterfaces", "requiredInterface");
            String providedInterface = requiredInterface.replace("providedInterfaces", "providedInterface");
            JSONObject componentObject = new JSONObject(providedInterface);

            // Component without first Component instance key
            JSONObject componentDescriptionJson = componentObject.getJSONObject("ComponentInstance");

            // satisfactionOfRequiredInterfaces
            JSONObject satisfactionOfRequiredInterfaces = componentDescriptionJson
                    .getJSONObject("satisfactionOfRequiredInterfaces");

            for (String key : satisfactionOfRequiredInterfaces.keySet()) {
                JSONObject keysJson = (satisfactionOfRequiredInterfaces.getJSONArray(key)).getJSONObject(0);
                if (keysJson.has(componentInstanceString)) {
                    JSONObject tempDict = keysJson.getJSONObject(componentInstanceString);
                    keysJson.remove(componentInstanceString);
                    satisfactionOfRequiredInterfaces.put(key, tempDict);
                }
            }
            return componentDescriptionJson.toString();
        }

        /**
         * Takes the class variables currentPopulation, currentCrossover, currentElitism, 
         * currentMaxDepth, currentGenerations, and currentTournament, and puts them into a protobuf message of the type ConfigOptions
         * as Population Size, Crossover Size, Elitism Size, Max Depth, Number of Generations, and Tournament Size
         *
         * @return ConfigOptions containing a list of ConfigurableParamters that each have a name, a current value, and a value domain consisting of min and max values
         */
        private ConfigOptions getOptConfig() {

            //ConfigOptions.Builder configBuilder = ConfigOptions.newBuilder();
            ArrayList<ConfigurableParameter> parameters = new ArrayList<>();
            ConfigurableParameter.Builder paramBuilder = ConfigurableParameter.newBuilder();
            paramBuilder = ConfigurableParameter.newBuilder()
                    .setName("POPULATION_SIZE")
                    .setMin(NumericalValue.newBuilder().setIntValue(10).build())
                    .setMax(NumericalValue.newBuilder().setIntValue(1000).build())
                    .setParamType(ConfigurableParameter.type.INTEGER);
            if(currentPopulation != UNSETPARAMETERVALUE) paramBuilder.setIntValue(currentPopulation);
            else paramBuilder.setNonSetParameter(emptyMessage.newBuilder().build());
            parameters.add(paramBuilder.build());

            paramBuilder = ConfigurableParameter.newBuilder()
                    .setName("CROSSOVER_SIZE")
                    .setMin(NumericalValue.newBuilder().setDoubleValue(0.0).build())
                    .setMax(NumericalValue.newBuilder().setDoubleValue(1.0).build())
                    .setParamType(ConfigurableParameter.type.DOUBLE);
            if(currentCrossover != UNSETPARAMETERVALUE) paramBuilder.setDoubleVal(currentCrossover);
            else paramBuilder.setNonSetParameter(emptyMessage.newBuilder().build());
            parameters.add(paramBuilder.build());

            paramBuilder = ConfigurableParameter.newBuilder()
                    .setName("ELITISM_SIZE")
                    .setMin(NumericalValue.newBuilder().setIntValue(0).build())
                    .setMax(NumericalValue.newBuilder().setIntValue(currentPopulation).build())
                    .setParamType(ConfigurableParameter.type.INTEGER);
            if(currentElitism != UNSETPARAMETERVALUE) paramBuilder.setIntValue(currentElitism);
            else paramBuilder.setNonSetParameter(emptyMessage.newBuilder().build());
            parameters.add(paramBuilder.build());

            paramBuilder = ConfigurableParameter.newBuilder()
                    .setName("MAX_DEPTH")
                    .setMin(NumericalValue.newBuilder().setIntValue(10).build())
                    .setMax(NumericalValue.newBuilder().setIntValue(20).build())
                    .setParamType(ConfigurableParameter.type.INTEGER);
            if(currentMaxDepth != UNSETPARAMETERVALUE) paramBuilder.setIntValue(currentMaxDepth);
            else paramBuilder.setNonSetParameter(emptyMessage.newBuilder().build());
            parameters.add(paramBuilder.build());

            paramBuilder = ConfigurableParameter.newBuilder()
                    .setName("NUMBER_OF_GENERATIONS")
                    .setMin(NumericalValue.newBuilder().setIntValue(1).build())
                    .setMax(NumericalValue.newBuilder().setIntValue(1000).build())
                    .setParamType(ConfigurableParameter.type.INTEGER);
            if(currentGenerations != UNSETPARAMETERVALUE) paramBuilder.setIntValue(currentGenerations);
            else paramBuilder.setNonSetParameter(emptyMessage.newBuilder().build());
            parameters.add(paramBuilder.build());

            paramBuilder = ConfigurableParameter.newBuilder()
                    .setName("TOURNAMENT_SIZE")
                    .setIntValue(currentTournament)
                    .setMin(NumericalValue.newBuilder().setIntValue(2).build())
                    .setMax(NumericalValue.newBuilder().setIntValue(10).build())
                    .setParamType(ConfigurableParameter.type.INTEGER);
            if(currentTournament != UNSETPARAMETERVALUE) paramBuilder.setIntValue(currentTournament);
            else paramBuilder.setNonSetParameter(emptyMessage.newBuilder().build());
            parameters.add(paramBuilder.build());


            return ConfigOptions.newBuilder().addAllParameters(parameters).build();
        }

        private void resetConfig(){
            this.currentPopulation = UNSETPARAMETERVALUE;
            this.currentCrossover = UNSETPARAMETERVALUE;
            this.currentElitism = UNSETPARAMETERVALUE;
            this.currentMaxDepth = UNSETPARAMETERVALUE;
            this.currentGenerations = UNSETPARAMETERVALUE;
            this.currentTournament = UNSETPARAMETERVALUE;
        }
        
        /**
         * Sets new values for the six configurable parameters of this Genetic Optimizer:
         * Population Size, Crossover Size, Elitism Size, Max Depth, Number of Generations, and Tournament Size
         * @param newConfigParameter containing the parameter with updated value
         * @return a SuccessReport with the success field set to true
         */
        private SuccessReport setOptConfig(ConfigurableParameter newConfigParameter) {
            isFirstRun = true;
            System.out.println(newConfigParameter);
            setParameter(newConfigParameter);
            return SuccessReport.newBuilder()
                    .setSuccess(true)
                    .setUpdatedConfigOptions(getOptConfig())
                    .build();
        }

        private SuccessReport setUp(SetUpRequest request) {
            isFirstRun = true;
            searchSpace = request.getSearchSpace().getComponentsList();
            label = request.getLabel().getNameOfLabel();
            optimizationFunctionName = request.getFunctions().getOptimizationFunctions(0);

            try {
                currentGroupId = 0;
                previousGroupId = 0;
                previousNumberOfCandidates = 0;
                geneticOptimizer = starter.setUp(label, searchSpace,
                        currentPopulation, currentCrossover, currentElitism,
                        currentGenerations, currentMaxDepth, currentTournament);
            } catch (IOException e) {
                e.printStackTrace();
            }
            return SuccessReport.newBuilder()
                    .setSuccess(true)
                    .setUpdatedConfigOptions(getOptConfig())
                    .build();
        }
        
        /**
         * Matches a ConfigurableParameter to a class variable and sets the class variable's value to that of the ConfigurableParameter
         * @param newParameter a ConfigurableParameter type containing the parameters name and its new value
         */
        private void setParameter(ConfigurableParameter newParameter) {
            String parameterName = newParameter.getName();
            int intValue = UNSETPARAMETERVALUE;
            double doubleValue = UNSETPARAMETERVALUE;
            if (newParameter.hasIntValue()) intValue = newParameter.getIntValue();
            else if(newParameter.hasDoubleVal()) doubleValue = newParameter.getDoubleVal();
            switch (parameterName) {
                case "POPULATION_SIZE":
                    currentPopulation = intValue;
                    break;
                case "CROSSOVER_SIZE":
                    currentCrossover = doubleValue;
                    break;
                case "ELITISM_SIZE":
                    currentElitism = intValue;
                    break;
                case "MAX_DEPTH":
                    currentMaxDepth = intValue;
                    break;
                case "NUMBER_OF_GENERATIONS":
                    currentGenerations = intValue;
                    break;
                case "TOURNAMENT_SIZE":
                    currentTournament = intValue;
                    break;
                default:
                    System.out.println("invalid name for Parameter");

            }
        }
    }

    /**
     * keeps looking for a free port until it finds one in the 50050+ range
     * louis pretty sure das ist falsch.
     *  @return the number of a free port equal or greater than 50050
     */
    static int getFreePort() {
        
        int port = 0;
        while (port < 50050) {
            try {
                ServerSocket ss = new ServerSocket(0);
                port = ss.getLocalPort();
                ss.close();
            } catch (IOException e) {
                continue;
            }
            return port;
        }
        return port;
    }
    
    /**
     * Calls the Frontend service's registerComponent() rpc to deliver a message containing
     * this optimizer module's individual name ("Java.GeneticOptimizer"),
     * this module's type (Optimizer), and this module's port number
     * 
     * @param port the numbered port where this module while be available
     * 
     */
    public void registerOnFrontend(int port) {
        PortSignIn signInInfo = PortSignIn.newBuilder()
                .setModuleName("Java.GeneticOptimizer")
                .setModulePort(port)
                .setComponentClass(ComponentClass.OPTIMIZER)
                .build();

        final ManagedChannel channel = ManagedChannelBuilder.forTarget(this.flaskServerPort).usePlaintext().build();
        FrontendBlockingStub stub = FrontendGrpc.newBlockingStub(channel);
        stub.registerComponent(signInInfo);
    }
    
    /**
     * Opens a server for the GeneticOptimizer' Service.
     * The service will provide the getCandidates(), getOptimizerConfig() and setOptimizerConfig() remote procedure calls
     * that are specifically tailored to this Genetic Optimizer
     * @param port the numbered port address where this service should be available at
     */
    private void serve(int port) {
        try {
            Server server = ServerBuilder.forPort(port)
                    .addService(new GeneOptService())
                    .build();
            server.start();
            System.out.println("Server has started at " + port);

            server.awaitTermination();
        } catch (Exception e) {
            e.printStackTrace();
        }
    }
    
    /**
     * finds a free port and uses the registerComponent() rpc to tell the 
     * Frontend module's server(listening at localhost 50050) which port this Genetic Optimizer will be listening at,
     * then starts a server at this port
     */
    private void startGeneticOptimizerServicer() {
        int port = getFreePort();
        this.registerOnFrontend(port);
        this.serve(port);
    }

    public static void main(String[] args) {
        GeneOptServer geneOpt = new GeneOptServer();
        if (args.length > 0){
            geneOpt.flaskServerPort = "localhost:" + args[0];
        }
        geneOpt.startGeneticOptimizerServicer();
    }
}