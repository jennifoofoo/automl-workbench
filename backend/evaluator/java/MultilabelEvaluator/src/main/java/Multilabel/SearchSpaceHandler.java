package Multilabel;


import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.Set;

import ai.libs.jaicore.components.api.IComponentRepository;
import ai.libs.jaicore.components.serialization.ComponentSerialization;
import org.json.JSONArray;
import org.json.JSONObject;



public class SearchSpaceHandler {
    private final String path;
    public ArrayList<String> searchSpace = new ArrayList<>();
    //private final IComponentRepository components;
    public Set<String> labels = new HashSet<>();
    public SearchSpaceHandler(String pathToSearchSpace) {
        this.path =pathToSearchSpace;
        try {
            this.getSearchSpace();
        } catch (IOException e) {
            System.out.println("Could not parse the searchspace");
        }
        //components = new ComponentSerialization().deserializeRepository(new File(this.path));
    }
    private void getSearchSpace(String pathToSearchSpace) throws IOException {
        Path path = Paths.get(pathToSearchSpace);
        String pathHead = path.getParent().toString();
        String content = new String(Files.readAllBytes(path));
        JSONObject component = new JSONObject(content);
        if (component.has("components")) {
            JSONArray components = component.getJSONArray("components");
            if (!components.isEmpty()) {
                JSONObject firstComponent = components.getJSONObject(0);
                JSONArray providedInterfaces = firstComponent.getJSONArray("providedInterface");
                for (int i = 0; i < providedInterfaces.length(); i++) {
                    labels.add(providedInterfaces.getString(i));
                }
                this.labels.add(firstComponent.getString("name"));
                this.searchSpace.add(content);
            }
        }

        if (component.has("include")) {
            JSONArray includes = component.getJSONArray("include");
            for (int i = 0; i < includes.length(); i++) {
                String subPath = includes.getString(i);
                String[] splitPath = Paths.get(pathHead, subPath).toString().split("\\\\");
                String newPath = String.join("/", splitPath);
                getSearchSpace(newPath);
            }
        }
    }

    public IComponentRepository getIComponentRepository() throws IOException {
        IComponentRepository repository = new ComponentSerialization().deserializeRepository(new File(this.path));
        return repository;
    }

    public void getSearchSpace() throws IOException {
        this.getSearchSpace(this.path);
    }
    public String getPath(){
        return this.path;
    }
    /*public String toString(IComponentRepository)
    public IComponentRepository getComponents(){
        return this.components;
    }
    public Set<String> getLabels(){
        return this.components.stream().flatMap(x -> x.getProvidedInterfaces().stream()).collect(Collectors.toSet());
    }

     */
    public static void main(String[] args) {
        SearchSpaceHandler sph = new SearchSpaceHandler("db/data/multi_label_classification/meka/mlplan-meka.json");
        ArrayList<String> sp = sph.searchSpace;
        System.out.println(sp);
        System.out.println(sph.labels);

    }
}
