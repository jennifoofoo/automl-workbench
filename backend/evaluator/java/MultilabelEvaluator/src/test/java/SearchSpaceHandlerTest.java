import Multilabel.IComponentDeserialiserMultiLabel;
import Multilabel.MultilabelClassifier;
import Multilabel.MultilabelEvaluator;
import Multilabel.SearchSpaceHandler;
import ai.libs.jaicore.components.api.IComponentRepository;
import ai.libs.jaicore.components.serialization.ComponentSerialization;
import ai.libs.jaicore.ml.classification.multilabel.dataset.IMekaInstances;
import ai.libs.jaicore.ml.classification.multilabel.dataset.MekaInstances;
import de.lrz.gitlab.automl.Candidate;
import de.lrz.gitlab.automl.SearchSpace;
import meka.core.A;
import org.api4.java.ai.ml.core.dataset.supervised.ILabeledDataset;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Assertions;

import com.google.protobuf.ByteString;
import de.lrz.gitlab.automl.*;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

public class SearchSpaceHandlerTest {
    @Test
    public void testGetSearchSpace() throws IOException {
        //parsing of searchspace to string with search space handler
        SearchSpaceHandler multiLabelSearchSpaceHandler = new SearchSpaceHandler("../../../../" + "db/data/multi_label_classification/meka/mlplan-meka.json");
        ArrayList<String> searchSpace = multiLabelSearchSpaceHandler.searchSpace;

        SearchSpace answer = SearchSpace.newBuilder()
                .addAllComponents(searchSpace)
                .setNameOfSearchSpace("../../../../" + "db/data/multi_label_classification/meka/mlplan-meka.json")
                .build();

        //deserialize the string searchspace to IComponenetRepository as done in the java genetic optimizer
        List<String> ss = answer.getComponentsList();
        IComponentRepository components = new ComponentSerialization().deserializeRepository(ss.get(0));
        for(int i = 1; i<ss.size(); i++){
            components.addAll(new ComponentSerialization().deserializeRepository(ss.get(i)));
        }
        //deserialize the json repo containing the searchspace directly to IComponentrepository as done in the past (this method yields the desired IComponentRepository)
        IComponentRepository oldComponents = new ComponentSerialization().deserializeRepository(new File( "../../../../" + "db/data/multi_label_classification/meka/mlplan-meka.json"));


        Assertions.assertEquals(components.size(), oldComponents.size());
        Assertions.assertEquals(components, oldComponents);
        Assertions.assertEquals(components.iterator().next().getName(), oldComponents.iterator().next().getName());
        Assertions.assertEquals(components.iterator().next().getParameterDependencies(), oldComponents.iterator().next().getParameterDependencies());
        Assertions.assertEquals(components.iterator().next().getParameters(), oldComponents.iterator().next().getParameters());


    }

}
