import pymongo
import json
from pymongo import MongoClient, InsertOne


client = pymongo.MongoClient("mongodb://evaluator:evaluator@localhost/automl?retryWrites=true&w=majority")
db = client.automl
collection = db.reports
requesting = []

with open('prototype.json') as f:
    myDict = json.load(f)
    requesting.append(InsertOne(myDict))

result = collection.bulk_write(requesting)
client.close()
