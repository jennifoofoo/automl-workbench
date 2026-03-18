package Multilabel;

import ai.libs.jaicore.components.api.IComponentInstance;
import ai.libs.jaicore.components.exceptions.ComponentInstantiationFailedException;
import ai.libs.jaicore.components.model.ComponentInstance;
import ai.libs.jaicore.components.model.ComponentUtil;
import ai.libs.jaicore.ml.classification.multilabel.evaluation.loss.*;
import ai.libs.jaicore.ml.classification.multilabel.learner.IMekaClassifier;
import ai.libs.jaicore.ml.core.evaluation.evaluator.SupervisedLearnerExecutor;
import ai.libs.jaicore.ml.core.filter.SplitterUtil;
import ai.libs.mlplan.meka.MekaPipelineFactory;

import com.fasterxml.jackson.databind.ObjectMapper;

import de.lrz.gitlab.automl.Candidate;
import de.lrz.gitlab.automl.Function;

import org.api4.java.ai.ml.classification.multilabel.evaluation.IMultiLabelClassification;
import org.api4.java.ai.ml.core.dataset.splitter.SplitFailedException;
import org.api4.java.ai.ml.core.dataset.supervised.ILabeledDataset;
import org.api4.java.ai.ml.core.evaluation.IPredictionAndGroundTruthTable;
import org.api4.java.ai.ml.core.evaluation.execution.ILearnerRunReport;
import org.api4.java.ai.ml.core.evaluation.execution.LearnerExecutionFailedException;
import org.api4.java.ai.ml.core.evaluation.execution.LearnerExecutionInterruptedException;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

public class MultilabelClassifier {

    private IMekaClassifier model;
    private List<ILabeledDataset<?>> trainValidationSplit;

    private IPredictionAndGroundTruthTable<int[], IMultiLabelClassification> resultTable;

    /**
     * instantiates a classifier out of the candidate that trains/validates on the given trainData,
     * splits the training data into training and validation data.
     * @param component specifies the component and the share of training/validation instances.
     *
     */
    public MultilabelClassifier(IComponentInstance component, float shareOfTrainingInstances, ILabeledDataset<?> trainValidationData) throws InterruptedException, SplitFailedException, ComponentInstantiationFailedException {
        this.model = deserializeModel(component);
        this.trainValidationSplit = SplitterUtil.getSimpleTrainTestSplit(trainValidationData, 334, shareOfTrainingInstances);
    }

    private IMekaClassifier deserializeModel(IComponentInstance component) throws ComponentInstantiationFailedException {
        MekaPipelineFactory factory = new MekaPipelineFactory();
        return factory.getComponentInstantiation(component);
    }

    public void train() throws LearnerExecutionFailedException, LearnerExecutionInterruptedException {
        SupervisedLearnerExecutor exec = new SupervisedLearnerExecutor();
        ILabeledDataset<?> trainingData = trainValidationSplit.get(0);
        ILabeledDataset<?> validationData = trainValidationSplit.get(1);
        ILearnerRunReport report = exec.execute(model, trainingData, validationData);
        this.resultTable = report.getPredictionDiffList().getCastedView(int[].class, IMultiLabelClassification.class);
    }

    public ArrayList<Function> getScores() {
        ArrayList<Function> scores = new ArrayList<>();
        scores.add(Function.newBuilder().setName("f1MacroAverageLoss")
                .setResult(new F1MacroAverageL().loss(resultTable))
                .build());
        scores.add(Function.newBuilder().setName("exactMatchLoss")
                .setResult(new ExactMatch().loss(resultTable))
                .build());
        scores.add(Function.newBuilder().setName("rankLoss")
                .setResult(new RankLoss().loss(resultTable))
                .build());
        return scores;
    }
}
