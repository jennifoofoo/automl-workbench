package Multilabel;

import com.mongodb.MongoException;
import com.mongodb.client.MongoClient;
import com.mongodb.client.MongoClients;
import com.mongodb.client.MongoCollection;
import com.mongodb.client.MongoDatabase;
import com.mongodb.client.result.InsertOneResult;
import de.lrz.gitlab.automl.Candidate;
import de.lrz.gitlab.automl.EvaluationData;
import de.lrz.gitlab.automl.Function;
import org.bson.Document;

import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

public class MongoConnector {
    private static final String connectionString = "mongodb://evaluator:evaluator@localhost/automl?retryWrites=true&w=majority";
    public static MongoClient mongoClient = MongoClients.create(connectionString);
    public static MongoDatabase database = mongoClient.getDatabase("automl");
    public static MongoCollection<Document> collection = database.getCollection("runs");

    public static void insert(double runID, Candidate candidate, EvaluationData evaluationData, long relativeRunStartTime, long executionTime, long endTime){
        String hexaCandidateHash ="";
        try {
            MessageDigest md5 = MessageDigest.getInstance("MD5");
            byte[] candidateHash = md5.digest(candidate.getComponentDescription().getBytes());
            for(byte b:candidateHash){
                hexaCandidateHash+=String.format("%02X", b);
            }
        } catch (NoSuchAlgorithmException e) {
            throw new RuntimeException(e);
        }

        Document scores = makeScoreDocument(evaluationData);

        try {
            InsertOneResult result = collection.insertOne(new Document()
                    .append("candidate_hash", hexaCandidateHash)
                    .append("run_id", runID)
                    .append("candidate",candidate.getComponentDescription())
                    .append("candidate_id", evaluationData.getId())
                    .append("status", evaluationData.getEvaluationStatus())
                    .append("scores", scores)
                    .append("current_run_relative_start_time", relativeRunStartTime)
                    .append("execution_time", executionTime)
                    .append("end_time", endTime));
            System.out.println("Success! Inserted document id: " + result.getInsertedId());
        } catch (MongoException me) {
            System.err.println("Unable to insert due to an error: " + me);
        }

    }
    private static Document makeScoreDocument(EvaluationData evaluationData){
        Document document = new Document();
        for (Function function:evaluationData.getFunctionList()){
            document.append(function.getName(), function.getResult());
        }
        return document;
    }
}
