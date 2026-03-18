package Multilabel;

import ai.libs.jaicore.components.api.IComponent;
import ai.libs.jaicore.components.api.IComponentInstance;
import ai.libs.jaicore.components.model.ComponentInstance;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;

import java.io.IOException;
import java.util.*;

public class IComponentDeserialiserMultiLabel {
    private Collection<? extends IComponent> possibleComponents;
    public IComponentDeserialiserMultiLabel(Collection<? extends IComponent> possibleComponents){
        this.possibleComponents = possibleComponents;
    }
    public ComponentInstance readFromJson(final String json) throws IOException {
        return this.readAsTree(new ObjectMapper().readTree(json));
    }
    public ComponentInstance readAsTree(final JsonNode p) throws IOException {
        if(MultilabelEvaluator.debug) {
            System.out.println("Node is:");
            System.out.println(p.toString());
        }
        ObjectMapper mapper = new ObjectMapper();
        // read the parameter values
        Map<String, String> parameterValues = new HashMap<>();
        Map<String, String> stringParameterValues = new HashMap<>();
        //todo louis unsure ob das das richtige ist
        if (p.has("parameterValues")) {
            parameterValues = mapper.treeToValue(p.get("parameterValues"), HashMap.class);
            for (Map.Entry<String, String> entry : parameterValues.entrySet()) {
                String key = entry.getKey().toString();
                String value = String.valueOf(entry.getValue());
                stringParameterValues.put(key, value);
            }
        }
        // read the component

        String componentName = p.get("component").get("name").toString().replace("\"", "");

        IComponent component = this.possibleComponents.stream().filter(c -> c.getName().equals(componentName)).findFirst().orElseThrow(NoSuchElementException::new);

        Map<String, List<IComponentInstance>> satisfactionOfRequiredInterfaces = new HashMap<>();

        // recursively resolve the requiredInterfaces
        // the node is
        JsonNode n = p.get("satisfactionOfRequiredInterfaces");
        if (n != null) {

            Iterator<String> fields = n.fieldNames();
            while (fields.hasNext()) {
                String key = fields.next();
                List<IComponentInstance> componentInstances = new ArrayList<>();
                    if(n.get(key).isArray()){
                        ArrayNode provisions = (ArrayNode) n.get(key);
                        for (JsonNode ci : provisions) {
                            if(ci.has("ComponentInstance")){
                                componentInstances.add(this.readAsTree(ci.get("ComponentInstance")));
                            } else{
                                componentInstances.add(this.readAsTree(ci));
                            }
                        } //todo louis
                    } else {
                        componentInstances.add(this.readAsTree(n.get(key)));
                    }
                satisfactionOfRequiredInterfaces.put(key, componentInstances);
                    //brCI.getSatisfactionOfRequiredInterfaces().put("W", Arrays.asList(j48CI));
            }
        }
        return new ComponentInstance(component, stringParameterValues, satisfactionOfRequiredInterfaces);
    }
}
