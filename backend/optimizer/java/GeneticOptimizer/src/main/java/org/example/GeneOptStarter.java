package org.example;
import java.io.IOException;
import java.util.List;

import ai.libs.jaicore.components.api.IComponentRepository;
import ai.libs.jaicore.components.model.SoftwareConfigurationProblem;
import ai.libs.jaicore.components.serialization.ComponentSerialization;
import ai.libs.jaicore.ml.hpo.ggp.IGrammarBasedGeneticProgrammingConfig;

/**
 * a class for setting up and starting the Genetic Optimizer
 */
public class GeneOptStarter {
       
    /**
     * instantiates the Genetic Optimizer and applies parameters
     * the Optimizer will already have started generating its first generation
     * @param label specifies what kind of Component is to be generated
     * @param searchSpace a list of string descriptions of components contained in the searchSpace
     * @param newPopulation the population size that should be used
     * @param newCrossover the crossover rate that should be used
     * @param newElitism the elitism size that should be used
     * @param newGenerations the number of generations that should be used
     * @param newMaxDepth the max depth that should be used
     * @param newTournament the tournament size that should be used
     * 
     * @return instantiated GeneticOptimizer
     */
    public GeneticOptimizer setUp(String label, List<String> searchSpace, int newPopulation, double newCrossover, int newElitism, int newGenerations, int newMaxDepth, int newTournament) throws IOException {
        //IComponentRepository components = new ComponentSerialization().deserializeRepository(new File(path));
        IComponentRepository components = new ComponentSerialization().deserializeRepository(searchSpace.get(0));
        for(int i = 1; i<searchSpace.size(); i++){
            components.addAll(new ComponentSerialization().deserializeRepository(searchSpace.get(i)));
        }
        SoftwareConfigurationProblem input = new SoftwareConfigurationProblem(components, label, null);
        GeneticOptimizer opt = new GeneticOptimizer(input, 4);
        changeConfig(opt, newPopulation, newCrossover, newElitism, newGenerations, newMaxDepth, newTournament);
        opt.update();
        return opt;
    }

    
    /**
     * changes parameter values in the GeneticOptimizer's actual config
     * 
     * @param opt the Genetic Optimizer whose config should be changed
     * @param population the population size that should be applied
     * @param crossover the crossover rate that should be applied
     * @param elitism the elitism size that should be applied
     * @param generations the number of generations that should be applied
     * @param maxDepth the max depth that should be applied
     * @param tournament the tournament size that should be applied
     */
    private void changeConfig(GeneticOptimizer opt, int population, double crossover, int elitism, int generations, int maxDepth, int tournament){
        IGrammarBasedGeneticProgrammingConfig config = opt.getConfig();
        if (config.getPopulationSize()!=population){
            config.setProperty("ggp.population_size", ""+population);
        }
        if (config.getCrossoverRate()!=crossover){
            config.setProperty("ggp.xover.rate", ""+crossover);
        }
        if (config.getElitismSize()!=elitism){
            config.setProperty("ggp.elitism_size", ""+elitism);
        }
        if (config.getNumGenerations()!=generations){
            config.setProperty("ggp.generations", ""+generations);
        }
        if (config.getMaxDepth()!=maxDepth){
            config.setProperty("ggp.max_depth", ""+maxDepth);
        }
        if (config.getTournamentSize()!=tournament){
            config.setProperty("ggp.tournament_size", ""+tournament);
        }
        System.out.println(opt.getConfig());
    } 
}
