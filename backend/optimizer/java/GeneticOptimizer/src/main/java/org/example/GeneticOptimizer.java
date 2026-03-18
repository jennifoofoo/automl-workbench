package org.example;

import ggo.GeneOptServer;
import java.io.File;
import java.io.IOException;
import java.util.*;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.stream.Collectors;
import java.util.stream.IntStream;

import ai.libs.jaicore.components.api.IComponentRepository;
import ai.libs.jaicore.components.serialization.ComponentSerialization;
import org.aeonbits.owner.Config;
import org.aeonbits.owner.ConfigFactory;
import org.api4.java.algorithm.events.IAlgorithmEvent;
import org.api4.java.algorithm.exceptions.AlgorithmException;
import org.api4.java.algorithm.exceptions.AlgorithmExecutionCanceledException;
import org.api4.java.algorithm.exceptions.AlgorithmTimeoutedException;
import org.api4.java.common.attributedobjects.IObjectEvaluator;
import org.api4.java.common.attributedobjects.ScoredItem;
import org.epochx.gr.op.crossover.WhighamCrossover;
import org.epochx.gr.op.init.GrowInitialiser;
import org.epochx.gr.op.mutation.WhighamMutation;
import org.epochx.gr.representation.GRCandidateProgram;
import org.epochx.representation.CandidateProgram;
import org.epochx.tools.grammar.Grammar;
import org.epochx.tools.random.MersenneTwisterFast;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import de.lrz.gitlab.automl.*;
import de.lrz.gitlab.automl.OptimizerGrpc.OptimizerImplBase;
import ai.libs.jaicore.basic.IOwnerBasedAlgorithmConfig;
import ai.libs.jaicore.basic.StatisticsUtil;
import ai.libs.jaicore.basic.algorithm.AOptimizer;
import ai.libs.jaicore.components.api.IComponentInstance;
import ai.libs.jaicore.components.exceptions.ComponentNotFoundException;
import ai.libs.jaicore.components.model.SoftwareConfigurationProblem;
import ai.libs.jaicore.ml.hpo.ggp.CFGConverter;
import ai.libs.jaicore.ml.hpo.ggp.IGrammarBasedGeneticProgrammingConfig;

/**
 * Grammar-based genetic programming is an evolutionary algorithm capable of
 * evolving individuals in the form of trees, where the trees are derived from a
 * context-free grammar (CFG).
 * As in standard evolutionary algorithms (EA), a population is maintained that
 * is evaluated by means of a fitness function and subsequently individuals are
 * recombined with each
 * other and mutated. In contrast to standard EAs, special operators need to be
 * applied to adhere to the rules imposed by the CFG and therefore to not
 * invalidate individuals.
 *
 * This specific implementation allows for both limiting the execution by number
 * of evaluations (generations*population_size) or a timeout. If the number of
 * generations is set to an
 * infeasible value, it will be assumed that the number of generations is set to
 * infinity and thus a timeout will be required. As soon as the timeout is hit,
 * the best solution seen so far
 * will be returned. If the timeout is set to an infeasible value, the number of
 * generations will be a required configuration value. When running the
 * algorithm, it will run to the specified
 * number of generation and return the best result found until this point. If
 * both stopping criterions are set, the algorithm will terminate with the
 * criterion that is first evaluated to true.
 * So, either the timeout is hit or the maximum number of generations reached.
 *
 * Random Restart:
 * Sometimes the algorithm may get stuck in local optima. To overcome this issue
 * and move away from the local optima, there is a soft reset option called
 * random restart. If random restart is
 * configured, every x generations the algorithm could not find any improvement,
 * the current population is wiped except for the best individuals (defined via
 * the elitism config). Then, the
 * population is filled up with new randomly sampled individuals. Thereby, the
 * algorithm is able to move to other areas of the search space easily (given
 * there are better fitness values).
 *
 * @author mwever
 *
 */

public class GeneticOptimizer
        extends AOptimizer<SoftwareConfigurationProblem<Double>, GeneticOptimizer.MyGGPSolutionCandidate, Double> {

    private GeneOptServer gos = new GeneOptServer();
    private Stack<IComponentInstance> currentPopulation;
    private Stack<Double> currentFitness = new Stack<Double>();
    public List<ConfigurableParameter> FRONT_CONFIG;
    private static final IGrammarBasedGeneticProgrammingConfig DEF_CONFIG = ConfigFactory
            .create(IGrammarBasedGeneticProgrammingConfig.class);
    private static final Logger LOGGER = LoggerFactory.getLogger(GeneticOptimizer.class);

    private final MersenneTwisterFast rng;
    private final IObjectEvaluator<IComponentInstance, Double> evaluator;
    private final CFGConverter converter;

    private final Map<String, Double> cacheMap = new HashMap<>();
    private Grammar grammar;
    private boolean firstRun = true;
    private boolean firstThread;
    private int actual_generation = 0;

    private AtomicInteger earlyStoppingCounter = new AtomicInteger(0);

    private ConcurrentLinkedQueue<MyGGPSolutionCandidate> ratedSolutionCandidatesInPopulation;

    private List<IComponentInstance> currentPopulationToBeEvaluated;
    private List<Double> fitnessValues = new ArrayList();
    private Semaphore sem = new Semaphore(0, true);
    private Semaphore sem2 = new Semaphore(0, true);

    public class MyGGPSolutionCandidate implements ScoredItem<Double> {

        private IComponentInstance ci;
        private final Double score;

        private MyGGPSolutionCandidate(final IComponentInstance ci, final Double score) {
            this.ci = ci;
            this.score = score;
        }

        public IComponentInstance getComponentInstance() {
            return this.ci;
        }

        @Override
        public Double getScore() {
            return this.score;
        }

    }

    public GeneticOptimizer(final SoftwareConfigurationProblem<Double> input, final long seed) {
        this(DEF_CONFIG, input, seed);
    }

    public GeneticOptimizer(final IOwnerBasedAlgorithmConfig config, final SoftwareConfigurationProblem<Double> input, final long seed) {
        super(config, input);
        this.rng = new MersenneTwisterFast(seed);
        this.evaluator = input.getCompositionEvaluator();
        this.converter = new CFGConverter(input.getComponents(), input.getRequiredInterface());
        this.ratedSolutionCandidatesInPopulation = new ConcurrentLinkedQueue<>();
    }

    @Override
    public IAlgorithmEvent nextWithException() throws InterruptedException, AlgorithmExecutionCanceledException, AlgorithmTimeoutedException, AlgorithmException {
        switch (this.getState()) {
            case CREATED:
                LOGGER.info("Setup GeneticOptimizer algorithm.");
                return this.activate();
            case ACTIVE:
                LOGGER.info("Start GeneticOptimizer run");
                Semaphore finished = new Semaphore(0);
                System.out.println("Start second thread");
                Thread evoThread = new Thread(() -> {
                    try {

                        String grammarString = GeneticOptimizer.this.converter.toGrammar();
                        LOGGER.debug("Generated the following grammar string for the provided component repository:\n{}", grammarString);
                        System.out.println("Generated grammar");
                        GeneticOptimizer.this.grammar = new Grammar(grammarString);
                        // For initializing the population.
                        GrowInitialiser initPop = new GrowInitialiser(GeneticOptimizer.this.rng, GeneticOptimizer.this.grammar, GeneticOptimizer.this.getConfig().getPopulationSize(), GeneticOptimizer.this.getConfig().getMaxDepth(), false);
                        // Set initial population list and sort the population
                        List<CandidateProgram> population = new ArrayList<>(initPop.getInitialPopulation());


                        int g = 0;
                        while (!Thread.currentThread().isInterrupted() && (GeneticOptimizer.this.getConfig().getNumGenerations() <= 0 || g < GeneticOptimizer.this.getConfig().getNumGenerations())) {

                            LOGGER.debug("Evaluate population of generation {}.", (g + 1));
                            GeneticOptimizer.this.evaluate(population, g);
                            Collections.sort(population, (o1, o2) -> Double.compare(((GRCandidateProgram) o1).getFitnessValue(), ((GRCandidateProgram) o2).getFitnessValue()));

                            // print fitness statistics of current generation if enabled.
                            if (GeneticOptimizer.this.getConfig().getPrintFitnessStats()) {
                                List<Double> fitnessList = population.stream().map(x -> ((GRCandidateProgram) x).getFitnessValue()).collect(Collectors.toList());
                                LOGGER.info("Generation #{} (population size: {}) - min: {} - mean: {} - max: {}", g + 1, fitnessList.size(), StatisticsUtil.min(fitnessList), StatisticsUtil.mean(fitnessList), StatisticsUtil.max(fitnessList));
                            }

                            // if early termination is activated and the number of generations without change exceeds the configured generations, stop the evolution
                            int generationsWithoutImprovementCounter = GeneticOptimizer.this.earlyStoppingCounter.getAndIncrement();
                            /*if (GeneticOptimizer.this.getConfig().getEarlyStopping() >= 1 && generationsWithoutImprovementCounter > GeneticOptimizer.this.getConfig().getEarlyStopping()) {
                                LOGGER.info("Best candidate did not change for {} generations: Thus, stop early.", GeneticOptimizer.this.getConfig().getEarlyStopping());
                                break;
                            }*/

                            List<CandidateProgram> offspring = new ArrayList<>(GeneticOptimizer.this.getConfig().getPopulationSize());
                            // keep elite
                            for (int i = 0; i < GeneticOptimizer.this.getConfig().getElitismSize(); i++) {
                                offspring.add(population.get(i));
                            }

                            // check whether thread has been interrupted. If so, terminate the algorithm.
                            if (Thread.interrupted()) {
                                LOGGER.debug("Thread got interrupted, exit GGP.");
                                throw new InterruptedException();
                            }

                            // if enabled, perform random restart every x generations
                            if (GeneticOptimizer.this.getConfig().getRandomRestart() > 0 && ((generationsWithoutImprovementCounter) % GeneticOptimizer.this.getConfig().getRandomRestart() == 0)) {
                                LOGGER.debug("It is about time to perform a random restart in generation {}. Randomly generate {} individuals for restart.", g,
                                        GeneticOptimizer.this.getConfig().getPopulationSize() - GeneticOptimizer.this.getConfig().getElitismSize());
                                GrowInitialiser randRestartPop = new GrowInitialiser(GeneticOptimizer.this.rng, GeneticOptimizer.this.grammar,
                                        GeneticOptimizer.this.getConfig().getPopulationSize() - GeneticOptimizer.this.getConfig().getElitismSize(), GeneticOptimizer.this.getConfig().getMaxDepth(), false);
                                offspring.addAll(randRestartPop.getInitialPopulation());
                            } else {
                                // fill up offspring with recombinations
                                while (offspring.size() < GeneticOptimizer.this.getConfig().getPopulationSize()) {
                                    if (Thread.interrupted()) {
                                        throw new InterruptedException();
                                    }

                                    CandidateProgram child1 = GeneticOptimizer.this.tournament(population).clone();
                                    CandidateProgram child2 = GeneticOptimizer.this.tournament(population).clone();

                                    double randomX = GeneticOptimizer.this.rng.nextDouble();
                                    if (randomX < GeneticOptimizer.this.getConfig().getCrossoverRate()) {
                                        WhighamCrossover xover = new WhighamCrossover(GeneticOptimizer.this.rng);
                                        CandidateProgram[] xoverprograms = xover.crossover(child1.clone(), child2.clone());
                                        if (xoverprograms != null) {
                                            child1 = xoverprograms[0];
                                            child2 = xoverprograms[1];
                                        }
                                    }

                                    child1 = GeneticOptimizer.this.mutate(child1);
                                    child2 = GeneticOptimizer.this.mutate(child2);

                                    offspring.add(child1);
                                    if (offspring.size() < GeneticOptimizer.this.getConfig().getPopulationSize()) {
                                        offspring.add(child2);
                                    }
                                }
                            }
                            population = offspring;
                            System.out.println("done with generation " + g + ". Going to next generation.");
                            g++;
                            this.actual_generation = g;
                        }
                    } catch (InterruptedException e) {
                        LOGGER.debug("GGP thread got interrupted, release semaphore and shutdown.");
                        Thread.currentThread().interrupt();
                    } catch (Exception e) {
                        LOGGER.error("Unexpected exception occurred and forced GGP to terminate.", e);
                        e.printStackTrace();
                    } finally {
                        finished.release();
                    }
                });
                evoThread.start();

                try {
                    if (this.getConfig().getTimeout().milliseconds() > 0) { // a timeout is specified, thus, finish with what occurs first: timeout or max generations reached
                        if (LOGGER.isDebugEnabled()) {
                            LOGGER.debug("Wait for {} ms", this.getConfig().getTimeout().milliseconds());
                        }
                        boolean acquired = finished.tryAcquire(this.getConfig().getTimeout().milliseconds(), TimeUnit.MILLISECONDS);
                        if (!acquired) {
                            LOGGER.debug("Timeout occurred for evo thread. Now shut it down.");
                            evoThread.interrupt();
                        }
                    } else { // no timeout configured: wait until max generations are reached.
                        finished.acquire();
                    }
                } catch (InterruptedException e) {
                    LOGGER.debug("Main GGP thread got interrupted, now interrupt evoThread.");
                    evoThread.interrupt();
                }
                return this.terminate();
            default:
                throw new IllegalStateException("Illegal state for this algorithm to run anything.");
        }
    }

    private CandidateProgram mutate(final CandidateProgram program) {
        CandidateProgram mutated = program.clone();
        if (this.rng.nextDouble() < this.getConfig().getMutationRate()) {
            WhighamMutation mutation = new WhighamMutation(this.rng);
            mutated = mutation.mutate(mutated);
        }
        return mutated;
    }

    private CandidateProgram tournament(final List<CandidateProgram> population) {
        List<CandidateProgram> candidates = new ArrayList<>(population);
        Collections.shuffle(candidates, new Random(this.rng.nextLong()));
        List<CandidateProgram> tournamentCandidates = IntStream.range(0, this.getConfig().getTournamentSize()).mapToObj(candidates::get).collect(Collectors.toList());
        Collections.sort(tournamentCandidates);
        return tournamentCandidates.get(0);
    }

    /**
    * Passes to the individuals the fitness calculated in the run
    * The thread waits here until there is a new fitness
    *
    * @param generation, the current generation, which is passed through
    * @param population
    */
    private void evaluate(final List<CandidateProgram> population, final int generation) throws InterruptedException {

        List<IComponentInstance> components = population.stream().map(x -> {
            try {
                return GeneticOptimizer.this.converter.grammarStringToComponentInstance(x.toString());
            } catch (ComponentNotFoundException e1) {
                return null;
            }
        }).collect(Collectors.toList());

        this.currentPopulationToBeEvaluated = components;
        this.currentPopulation = setStackCurrentPopulation();
        //Thread waits for the fitness
        this.sem.release();
        this.sem2.acquire();

        // Hands over fitness to the individual
        if(!this.fitnessValues.isEmpty()){
            for (int i = 0; i < population.size(); i++) {
                GRCandidateProgram realInd = ((GRCandidateProgram) population.get(i));
                realInd.setFitnessValue(this.fitnessValues.get(i));
            }
        }
    }

    public List<MyGGPSolutionCandidate> getLastRatedPopulation() {
        return new ArrayList<>(this.ratedSolutionCandidatesInPopulation);
    }

    @Override
    public IGrammarBasedGeneticProgrammingConfig getConfig() {
        return (IGrammarBasedGeneticProgrammingConfig) super.getConfig();
    }


    public List<IComponentInstance> getCurrentPopulationToBeEvaluated() {
        return this.currentPopulationToBeEvaluated;
    }

    /**
    * Creates a stack with all individuals of the population
    *
    * @return the initialized stack with the individuals
    */
    public Stack<IComponentInstance> setStackCurrentPopulation() {
        this.currentPopulation = new Stack();

        for(IComponentInstance ind : this.currentPopulationToBeEvaluated) {
            currentPopulation.push(ind);
        }
        return currentPopulation;
    }
    
    /**
    * Takes the number of required candidates from the stack and adds them to a list, which is then passed to the controller in the run method
    * @param numberOfCandidates, number of candidates surveyed by the controller
    * @param currentPopulation, Candidates in the stack that have not yet been evaluated
    * @return a list with the individuals of number of Candidates
    */
    public ArrayList<String> stackCurrentPopulation(Stack<IComponentInstance> currentPopulation, int numberOfCandidates) {
       
       ArrayList<String> currentCandidates = new ArrayList<String>();
       for(int i=0; i<numberOfCandidates; i++){
           String candidate = (currentPopulation.pop().toString());
           currentCandidates.add(candidate);
        }
        return currentCandidates;
    }

    /**
    * As long as the stack of the population is not empty, the individuals are returned from the stack stackCurrentPopulation
    * You get fitness values for the individuals and store them in a fitness stack
    * When all individuals of a generation have received a fitness, the thread waits for the next optimization
    * In the very last generation you pass only an empty list
    *
    * @param fitness, contains the fitness for the individuals
    * @return the requested number of current individuals from the stack
    */
    public ArrayList<String> run(int numberOfCandidates, String label, List<String> searchspace, String evaluationFunction, List<Double> fitness) throws InterruptedException {

        System.out.println(this.currentFitness.size());
        if(firstRun){
            this.sem.acquire();
            firstRun = false;
        }

        // read fitness in the stack
        for(double i : fitness){
            this.currentFitness.push(i);
        }
        System.out.println("current fitness size " + currentFitness.size());

        if (this.currentFitness.size() == getCurrentPopulationToBeEvaluated().size()){
            List fitnessList = new ArrayList<Double>();
            for(int i = 0; i< getCurrentPopulationToBeEvaluated().size(); i++){
                Double fit = this.currentFitness.pop();
                fitnessList.add(fit);
            }
            //set fitness Values for next evaluation
            this.fitnessValues = fitnessList;
            //Thread waits and executes the evaluation
            this.sem2.release();
            this.sem.acquire();

            if(this.actual_generation == this.getConfig().getNumGenerations()){
                  System.out.println("no more generations left");
                  ArrayList<String> last = new ArrayList<>();
                  return last;
            }
        }

        ArrayList<String> currentCandidates = stackCurrentPopulation(this.currentPopulation, numberOfCandidates);

        return currentCandidates;
    }

    /**
    * Starts the thread that runs the Genetic Optimizer
    */
    public void update (){
        //Thread runs the Genetic optimizer
        new Thread(() -> {
            try {
                System.out.println("Run first thread");
                System.out.println(this);
                this.call(); // run optimizer
                System.out.println(this.getConfig());

            } catch (AlgorithmTimeoutedException | InterruptedException | AlgorithmExecutionCanceledException | AlgorithmException e) {
                e.printStackTrace();
            }
            finally {
                System.out.println("Finish first thread");
                this.sem.release();
            }
        }).start();
    }


}