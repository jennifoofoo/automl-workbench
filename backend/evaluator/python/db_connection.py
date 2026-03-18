from pymongo import MongoClient, InsertOne
import hashlib
import time
from db.interface_pb2 import Candidate, EvaluationData


class MongoConnector:

    def __init__(self):
        CONNECTION_STRING = "mongodb://evaluator:evaluator@localhost/automl?retryWrites=true&w=majority"
        try:
            self.client = MongoClient(CONNECTION_STRING)
            self.db = self.client.automl
            self.collection = self.db.runs
            self.connection_alive = True
        except Exception as e:
            print(e)
            print("DB connection could not be established, data will not be written to DB")
            self.connection_alive = False

    def insert(self, run_id, candidate: Candidate, evaluation_data: EvaluationData, run_relative_start_time,
               execution_time, end_time):
        json = self.make_json(run_id, candidate, evaluation_data, run_relative_start_time, execution_time, end_time)
        if self.connection_alive:
            try:
                self.collection.insert_one(json)
            except Exception as e:
                print(json)
                self.connection_alive = False
        else:
            print(json)

    def make_json(self, run_id, candidate: Candidate, evaluation_data, run_relative_start_time, execution_time,
                  end_time):
        candidate_hash = hashlib.md5(candidate.componentDescription.encode('utf-8')).hexdigest()
        scores = self.make_scores_dict(evaluation_data)
        json = {
            "candidate_hash": candidate_hash,
            "run_id": run_id,
            "candidate": candidate.componentDescription,
            "candidate_id": evaluation_data.id,
            "status": EvaluationData.status.Name(evaluation_data.evaluationStatus),
            "scores": scores,
            "current_run_relative_start_time": run_relative_start_time,
            "execution_time": execution_time,
            "end_time": end_time
        }
        return json

    def make_scores_dict(self, evaluation_data):
        scores: dict = {}
        for function_item in evaluation_data.function:
            scores[function_item.name] = function_item.result
        return scores

    def __del__(self):
        self.client.close()

    if __name__ == "__main__":
        CONNECTION_STRING = "mongodb://evaluator:evaluator@localhost/automl?retryWrites=true&w=majority"
        client = MongoClient(CONNECTION_STRING)
        db = client.automl
        collection = db.runs
        items = collection.find()
        for item in items:
            print(item)
