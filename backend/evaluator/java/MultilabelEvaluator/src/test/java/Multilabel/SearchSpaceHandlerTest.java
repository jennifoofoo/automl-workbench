package Multilabel;

import ai.libs.jaicore.components.api.IComponentRepository;
import ai.libs.jaicore.components.serialization.ComponentSerialization;
import org.junit.Assert;
import org.junit.Test;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;

public class SearchSpaceHandlerTest {
    @Test
    public void testGetSearchSpace() throws IOException {
        SearchSpaceHandler multiLabelSearchSpaceHandler = new SearchSpaceHandler("db/data/multi_label_classification/meka/mlplan-meka.json");
        multiLabelSearchSpaceHandler.getSearchSpace();
        ArrayList<String> searchSpace = multiLabelSearchSpaceHandler.searchSpace;
        IComponentRepository components = new ComponentSerialization().deserializeRepository(searchSpace.get(0));
        for(int i = 1; i<searchSpace.size(); i++){
            components.addAll(new ComponentSerialization().deserializeRepository(searchSpace.get(i)));
        }
        IComponentRepository oldComponents = new ComponentSerialization().deserializeRepository(new File("db/data/multi_label_classification/meka/mlplan-meka.json"));
        System.out.println(components);
        System.out.println(oldComponents);
        Assert.assertEquals(components.size(), oldComponents.size());
        Assert.assertEquals(components, oldComponents);
        System.out.println("TEST");
    }
}
