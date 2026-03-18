package Multilabel;

import com.google.protobuf.ByteString;
import de.lrz.gitlab.automl.PortSignIn.ComponentClass;
import de.lrz.gitlab.automl.FrontendGrpc.FrontendBlockingStub;
import de.lrz.gitlab.automl.*;

import java.io.IOException;
import java.net.ServerSocket;
import java.util.ArrayList;

import io.grpc.Server;
import io.grpc.ServerBuilder;
import io.grpc.stub.StreamObserver;
import io.grpc.ManagedChannel;
import io.grpc.ManagedChannelBuilder;


public class EvaluatorServicer{
    public static final int MAXIMUMPORT = 50050;
    private String flaskServerPort = "localhost:50050";
    private static class MultilabelEvaluatorService extends de.lrz.gitlab.automl.EvaluatorGrpc.EvaluatorImplBase{
        private final MultilabelEvaluator evaluator;
        public MultilabelEvaluatorService(){
            this.evaluator = new MultilabelEvaluator();

        }


        /**
         * the getSearchSpace() remote procedure call for this service
         * @param request
         * @param responseObserver
         * returns (SearchSpacePath) via the response observer
         */
        @Override
        public void getSearchSpace(emptyMessage request, StreamObserver<SearchSpace> responseObserver) {
            communicateToUser("sending searchspace");
                SearchSpace answer = SearchSpace.newBuilder()
                        .addAllComponents(evaluator.getSearchSpace())
                        .setNameOfSearchSpace(evaluator.pathToSearchspace)
                        .build();
                responseObserver.onNext(answer);
                responseObserver.onCompleted();
                    }

        public void evaluateCandidates(Candidates request, StreamObserver<EvaluationReport> responseObserver) {
            communicateToUser("Evaluating candidates:");
            communicateToUser(request.getCandidateList().toString());
            if(request.getCandidateList().isEmpty()){
                responseObserver.onError(new Exception("There is no candidate to evaluate, the list is empty."));
                communicateToUser("There is no candidate in this list...");
            } else {
                EvaluationReport report = evaluator.getEvaluationReport(request);
                responseObserver.onNext(report);
                responseObserver.onCompleted();
            }
        }

        public void getEvaluatorConfig(emptyMessage request, StreamObserver<ConfigOptions> responseObserver) {
            communicateToUser("sending configuration to frontend");
            responseObserver.onNext(evaluator.getConfigOptions());
            System.out.println(evaluator.getConfigOptions().getParametersList());
            responseObserver.onCompleted();
        }

        /**
         * the setEvaluatorConfig rpc, sets the evaluator config as specified in request and returns a success report
         * @param request configuarion specification
         * @param responseObserver
         */
        public void setEvaluatorConfig(ConfigurableParameter request, StreamObserver<SuccessReport> responseObserver) {
            communicateToUser("changing configuration");
            try {
                evaluator.changeParameter(request);
                SuccessReport successReport = SuccessReport.newBuilder()
                        .setSuccess(true)
                        .setUpdatedConfigOptions(evaluator.getConfigOptions())
                        .build();
                responseObserver.onNext(successReport);
                responseObserver.onCompleted();
            } catch (Exception e){
                SuccessReport successReport = SuccessReport.newBuilder()
                                .setSuccess(false)
                                .setErrorDescription(e.getMessage())
                        .setUpdatedConfigOptions(evaluator.getConfigOptions())
                                        .build();
                communicateToUser(e.getMessage());
                responseObserver.onNext(successReport);
                responseObserver.onCompleted();
            }
        }

        //rpc resetEvaluatorConfig
        public void resetEvaluatorConfig(emptyMessage request, StreamObserver<ConfigOptions> responseObserver){
            communicateToUser("resetting config");
            evaluator.resetConfig();
            responseObserver.onNext(evaluator.getConfigOptions());
            responseObserver.onCompleted();
        }

        @Override
        public StreamObserver<FileUploadMessage> uploadDataSet(StreamObserver<SuccessReport> responseObserver) {
            communicateToUser("saving new data set");
            return new StreamObserver<FileUploadMessage>() {
                private String fileName;
                private ByteString fileData;
                @Override
                public void onNext(FileUploadMessage value) {
                    if(value.hasName()) fileName = value.getName();
                    else if(fileData != null) fileData.concat(value.getChunk());
                    else fileData = value.getChunk();
                }

                @Override
                public void onError(Throwable t) {
                    responseObserver.onNext(SuccessReport.newBuilder()
                            .setSuccess(false)
                            .setErrorDescription(t.getMessage())
                            .build());
                    responseObserver.onError(t);
                }

                @Override
                public void onCompleted() {
                    communicateToUser("saved new data set "+fileName);
                    try {
                        evaluator.saveDataSet(fileName, fileData);
                        SuccessReport successReport = SuccessReport.newBuilder()
                                .setSuccess(true)
                                .setUpdatedConfigOptions(evaluator.getConfigOptions())
                                .build();
                        responseObserver.onNext(successReport);
                        responseObserver.onCompleted();
                    } catch (Exception e){
                        SuccessReport successReport = SuccessReport.newBuilder()
                                .setSuccess(false)
                                .setErrorDescription(e.getMessage())
                                .setUpdatedConfigOptions(evaluator.getConfigOptions())
                                .build();
                        communicateToUser(e.getMessage());
                        responseObserver.onNext(successReport);
                        responseObserver.onCompleted();
                    }
                }
            };
        }

        /**
         * the getLabel rpc, returns the label of the configuration of the evaluator
         * @param request
         * @param responseObserver
         */
        public void getLabel(emptyMessage request, StreamObserver<Label> responseObserver) {
            communicateToUser("sending label");
            responseObserver.onNext(evaluator.getLabel());
            responseObserver.onCompleted();
        }

        public void getOptimizationFunction(emptyMessage request, StreamObserver<OptimizationFunction> responseObserver) {
            communicateToUser("sending optimization function");
            ArrayList<String> functionNames = new ArrayList<>();
            functionNames.add("f1MacroAverageLoss");
            //functionNames.add("rankLoss");
            //functionNames.add("exactMatchLoss");
            OptimizationFunction function = OptimizationFunction.newBuilder().addAllOptimizationFunctions(functionNames).build();
            responseObserver.onNext(function);
            responseObserver.onCompleted();
        }
    }

    public void setFlaskServerPort(String flaskServerPort){
        this.flaskServerPort = flaskServerPort;
    }
    /**
     * keeps looking for a free port until it finds one smaller than the maximumport
     *  @return the number of a free port smaller than maximumport
     */
    static int getFreePort() {

        int port = 0;
        while (port < MAXIMUMPORT) {
            try {
                ServerSocket serverSocket = new ServerSocket(0);
                port = serverSocket.getLocalPort();
                serverSocket.close();
            } catch (IOException e) {
                continue;
            }
            return port;
        }
        return port;
    }

    /**
     * Calls the Frontend service's registerComponent() rpc to deliver a message containing
     * this evaluators individual name,
     * this module's type (Evaluator), and this module's port number
     *
     * @param port the numbered port where this module while be available
     *
     */
    public void registerOnFrontend(int port) {

        PortSignIn signInInfo = PortSignIn.newBuilder()
                .setModuleName("Java.MultilabelEvaluator")
                .setModulePort(port)
                .setComponentClass(ComponentClass.EVALUATOR)
                .build();

        final ManagedChannel channel = ManagedChannelBuilder.forTarget(flaskServerPort).usePlaintext().build();
        FrontendBlockingStub stub = FrontendGrpc.newBlockingStub(channel);
        stub.registerComponent(signInInfo);
    }
    /**
     * Opens a server for the MultilabelEvaluator Service.
     * The service will provide the RPCs as defined in the proto for the MultilabelEvaluator
     * @param port the numbered port address where this service should be available at
     */
    private void serve(int port) {
        try {
            Server server = ServerBuilder.forPort(port)
                    .addService(new MultilabelEvaluatorService())
                    .build();
            server.start();
            communicateToUser("Server has started at " + port);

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
    private void startWithRandomPort() {
        int port = getFreePort();
        this.registerOnFrontend(port);
        this.serve(port);
    }

    /**
     * starts the server and the servicer.
     * @param args uses the first argument as the specified port. If no first Argument is given or the
     */
    public static void main(String[] args) {
        if(args.length >= 1 && args[0] != null){
            try{
                String flaskServerPort = args[0];

            if(Integer.parseInt(flaskServerPort) > 0){
                createAndStartRandomPort(flaskServerPort);
            } else {
                communicateToUser("Not a sensible port, using the default port instead");
                createAndStartRandomPort();
            }
            } catch (NumberFormatException e){
                createAndStartRandomPort();
            }
        } else createAndStartRandomPort();


    }
    public static void createAndStartRandomPort(){
        int port = getFreePort();
        createAndStart(port);
    }

    public static void createAndStartRandomPort(String flaskServerPort) {
        int port = getFreePort();
        createAndStart(port, flaskServerPort);
    }

    /**
     * to be used with a free port
     * @param port integer of a port (>0, < MaximumPort) that is currently not used
     */
    public static void createAndStart(int port){
        communicateToUser("Starting the MultilabelEvaluator server");
        EvaluatorServicer servicer = new EvaluatorServicer();
        servicer.registerOnFrontend(port);
        servicer.serve(port);
    }
    /**
     * to be used with a free port
     * @param port integer of a port (>0, < MaximumPort) that is currently not used
     * @param flaskServerPort String of flask server port
     */
    public static void createAndStart(int port, String flaskServerPort){
        communicateToUser("starting the servicer...");
        EvaluatorServicer servicer = new EvaluatorServicer();
        servicer.setFlaskServerPort("localhost:" + flaskServerPort);
        servicer.registerOnFrontend(port);
        servicer.serve(port);
    }

    public static void communicateToUser(String message){
        System.out.println(message);
    }

}