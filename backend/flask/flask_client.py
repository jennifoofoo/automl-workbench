import os
import sys
import argparse
import grpc
import json
import pymongo
from pathlib import Path
from flask import Flask, redirect, make_response, jsonify, request
from flask_cors import CORS
from google.protobuf.json_format import MessageToDict, ParseDict

from backend.searchspace_visualisation.searchspace_visualizer import SearchspaceVisualizer

project_root = Path(__file__).parents[4]
sys.path.append(os.path.join(project_root, "db"))
import db.interface_pb2 as pb2
import db.interface_pb2_grpc as pb2_grpc
from bson.json_util import dumps


app = Flask(__name__)
CORS(app)

#command line argument for flask_server and flask_client ports
parser = argparse.ArgumentParser(description= 'ports for flask server and client')
parser.add_argument('--flask_server_port', '--fsp', default='50050', type = str, help='enter flask-server port or use the default port by not using this argument')
parser.add_argument('--flask_client_port', '--fcp', default='50000', type=str, help='enter flask-client port or use the default port by not using this argument')
args = parser.parse_args()
flask_server_port = args.flask_server_port
flask_client_port = args.flask_client_port


#db connection:
client = pymongo.MongoClient("mongodb://evaluator:evaluator@localhost/automl?retryWrites=true&w=majority")
# Access the "automl" database
db = client["automl"]
# Access the "runs" collection
runs_collection = db["runs"]


optimizerlist = []
evaluatorlist = []
controllerlist = []


selected_controller_port = ""
selected_optimizer_port = ""
selected_evaluator_port = ""

running = False

data_iterator = []

map_dict = {'evaluator.python.sklearn':'Evaluator',
            'BasicController':'Basic Controller',
            'HyperbandController':'Hyperband Controller',
            'RandomOptimizer':'Random Optimizer'}

def get_available_components(components:list, component_type:str):
    other_list = []
    for controller in components:
        final_controller_dict = {}
        if controller['componentName'] in map_dict:
            final_controller_dict["componentName"] = map_dict[controller['componentName']]
        else: final_controller_dict["componentName"] = controller['componentName']
        final_controller_dict["port"] = controller["port"]
        other_list.append(final_controller_dict)
    result = {component_type: other_list}
    response_json = make_response(jsonify(result))
    return response_json

## Controller-API (FLASK)

@app.route("/set-controller", methods=["POST"])
def set_controller():
    content_type = request.headers.get('Content-Type')
    if content_type == 'application/json':
        data = request.json
        global selected_controller_port
        selected_controller_port = data["_port"]
        return jsonify(data)
    else: return "The content-type of the request is not a JSON."


@app.route("/get-available-controllers")
def get_available_controllers():
    with grpc.insecure_channel("localhost:" + flask_server_port) as channel:
        stub = pb2_grpc.FrontendStub(channel)
        response = stub.sendPorts(pb2.emptyMessage())
        components_and_ports = MessageToDict(response)
        controllers = components_and_ports["controllers"]
        my_response = get_available_components(controllers,"Controllers:")
        return my_response


@app.get("/get-controller-config")
def get_controller_config():
    connection_string = 'localhost:' + str(selected_controller_port)
    with grpc.insecure_channel(connection_string) as channel:
        stub = pb2_grpc.ControllerStub(channel)
        message = pb2.emptyMessage()
        controller_response = stub.getControllerConfig(message)
        controller_config = MessageToDict(controller_response)
        response = make_response(jsonify(controller_config))
        response.headers['Access-Control-Allow-Origin'] = '*'
        return response


@app.route("/set-controller-config", methods=["POST"])
def set_controller_config():
    content_type = request.headers.get('Content-Type')
    if content_type == 'application/json':
        data = request.json
        json_data = json.loads(json.dumps(data))
        mydata = json_data["configurableParameter"]
        message = ParseDict(mydata, pb2.ConfigurableParameter())
        with grpc.insecure_channel('localhost:' + str(selected_controller_port)) as channel:
            stub = pb2_grpc.ControllerStub(channel)
            controller_response = stub.setControllerConfig(message)
            controller_config = MessageToDict(controller_response)
            response = make_response(jsonify(controller_config))
            response.headers['Access-Control-Allow-Origin'] = '*'
            return response
    else:
        return "It's honest work but this ain't a json"
@app.route("/reset-controller-config")
def reset_controller_config():
    with grpc.insecure_channel("localhost:" + str(selected_controller_port)) as channel:
        stub = pb2_grpc.ControllerStub(channel)
        message = pb2.emptyMessage()
        backend_response = stub.resetControllerConfig(message)
        config = MessageToDict(backend_response)
        response = make_response(jsonify(config))
        response.headers['Access-Control-Allow-Origin'] = '*'
        return response


## Optimizer-API (FLASK)

@app.route("/set-optimizer", methods=["POST"])
def set_optimizer():
    content_type = request.headers.get('Content-Type')
    if content_type == 'application/json':
        data = request.json
        global selected_optimizer_port
        selected_optimizer_port = data["_port"]
        return jsonify(data)
    else: return "The content-type of the request is not a JSON."


@app.route("/get-available-optimizers")
def get_available_optimizers():
    with grpc.insecure_channel("localhost:" + flask_server_port) as channel:
        stub = pb2_grpc.FrontendStub(channel)
        message = pb2.emptyMessage()
        response = stub.sendPorts(message)
        componentsAndPorts = MessageToDict(response)
        optimizers = componentsAndPorts["optimizers"]
        my_response = get_available_components(optimizers,"Optimizers:")
        return my_response


@app.route("/get-optimizer-config")
def get_optimizer_config():
    connection_string = 'localhost:' + str(selected_optimizer_port)
    with grpc.insecure_channel(connection_string) as channel:
        stub = pb2_grpc.OptimizerStub(channel)
        message = pb2.emptyMessage()
        optimizer_response = stub.getOptimizerConfig(message)
        opt_config = MessageToDict(optimizer_response)
        response = make_response(jsonify(opt_config))
        response.headers['Access-Control-Allow-Origin'] = '*'
        return response


@app.route("/set-optimizer-config", methods=["POST"])
def set_optimizer_config():
    content_type = request.headers.get('Content-Type')
    if content_type == 'application/json':
        data = request.json
        json_data = json.loads(json.dumps(data))
        mydata = json_data["configurableParameter"]
        message = ParseDict(mydata, pb2.ConfigurableParameter())
        with grpc.insecure_channel("localhost:" + str(selected_optimizer_port)) as channel:
            stub = pb2_grpc.OptimizerStub(channel)
            setter_response = stub.setOptimizerConfig(message)
            new_config = MessageToDict(setter_response)
            response = make_response(jsonify(new_config))
            response.headers['Access-Control-Allow-Origin'] = '*'
            return response
    else:
        return "It's honest work but this ain't a json"

@app.route("/reset-optimizer-config")
def reset_optimizer_config():
    with grpc.insecure_channel("localhost:" + str(selected_optimizer_port)) as channel:
        stub = pb2_grpc.OptimizerStub(channel)
        message = pb2.emptyMessage()
        optimizer_response = stub.resetOptimizerConfig(message)
        config = MessageToDict(optimizer_response)
        response = make_response(jsonify(config))
        response.headers['Access-Control-Allow-Origin'] = '*'
        return response

## Evaluator-API (FLASK)

@app.route("/set-evaluator", methods=["POST"])
def set_evaluator():
    content_type = request.headers.get('Content-Type')
    if content_type == 'application/json':
        data = request.json
        global selected_evaluator_port
        selected_evaluator_port = data["_port"]
        return data
    else: return "Fail on set-evaluator"


@app.route("/get-available-evaluators")
def get_available_evaluators():
    with grpc.insecure_channel("localhost:" + flask_server_port) as channel:
        stub = pb2_grpc.FrontendStub(channel)
        message = pb2.emptyMessage()
        response = stub.sendPorts(message)
        componentsAndPorts = MessageToDict(response)
        evaluators = componentsAndPorts["evaluators"]
        my_response = get_available_components(evaluators,"Evaluator:")
        return my_response


@app.route("/get-evaluator-config")
def get_evaluator_config():
    connection_string = 'localhost:' + str(selected_evaluator_port)
    with grpc.insecure_channel(connection_string) as channel:
        stub = pb2_grpc.EvaluatorStub(channel)
        message = pb2.emptyMessage()
        evaluator_response = stub.getEvaluatorConfig(message)
        eval_config = MessageToDict(evaluator_response)
        response = make_response(jsonify(eval_config))
        response.headers['Access-Control-Allow-Origin'] = '*'
        return response


@app.route("/set-evaluator-config", methods=["POST"])
def set_evaluator_config():
    content_type = request.headers.get('Content-Type')
    if content_type == 'application/json':
        data = request.json
        json_data = json.loads(json.dumps(data))
        mydata = json_data["configurableParameter"]
        message = ParseDict(mydata, pb2.ConfigurableParameter())
        with grpc.insecure_channel("localhost:" + str(selected_evaluator_port)) as channel:
            stub = pb2_grpc.EvaluatorStub(channel)
            setter_response = stub.setEvaluatorConfig(message)
            new_config = MessageToDict(setter_response)
            response = make_response(jsonify(new_config))
            response.headers['Access-Control-Allow-Origin'] = '*'
            return response
    else:
        return "It's honest work but this ain't a json"

@app.route("/upload-data-set", methods=["POST"])
def upload_data_set():
    content_type = request.headers.get('Content-Type')
    if content_type == 'application/json':
        data = request.json
        json_data = json.loads(json.dumps(data))
        global data_iterator
        if 'name' in json_data:
            name_message = ParseDict(json_data, pb2.FileUploadMessage())
#        name_message = pb2.FileUploadMessage(name=json_data['name'])
            data_iterator = [name_message] #.append(name_message)#
            return {}
        elif 'chunk' in json_data:
            #data_chunk = pb2.FileUploadMessage(chunk=json_data['chunk'].encode('utf-8'))
            data_chunk = ParseDict(json_data, pb2.FileUploadMessage())
            data_iterator.append(data_chunk)
            return {}
        else: # end of the request
            with grpc.insecure_channel("localhost:" + str(selected_evaluator_port)) as channel:
                stub = pb2_grpc.EvaluatorStub(channel)
                stub_response = stub.uploadDataSet(iter(data_iterator))
                response = make_response(jsonify(MessageToDict(stub_response)))
                response.headers['Access-Control-Allow-Origin'] = '*'
                return response
    else:
        return "It's honest work but this ain't a json"

@app.route("/reset-evaluator-config", methods=["GET"])
def reset_evaluator_config():
    with grpc.insecure_channel("localhost:" + str(selected_evaluator_port)) as channel:
        stub = pb2_grpc.EvaluatorStub(channel)
        message = pb2.emptyMessage()
        evaluator_response = stub.resetEvaluatorConfig(message)
        eval_config = MessageToDict(evaluator_response)
        response = make_response(jsonify(eval_config))
        response.headers['Access-Control-Allow-Origin'] = '*'
        return response


# Run Pipeline API - Flask

@app.route("/run-pipeline")
def run():
    global running
    running = True
    controller_channel = grpc.insecure_channel('localhost:' + str(selected_controller_port))
    controller_stub = pb2_grpc.ControllerStub(controller_channel)
    ports = pb2.PortAddresses(optimizerPort=int(selected_optimizer_port), evaluatorPort=int(selected_evaluator_port))
    run_response = controller_stub.runController(ports)
    run_resp = MessageToDict(run_response)
    response = make_response(jsonify(run_resp))
    response.headers['Access-Control-Allow-Origin'] = '*'
    running = False
    return response

@app.route("/get-searchspace-visualisation")
def get_searchspace_visualisation():
    with grpc.insecure_channel("localhost:" + str(selected_evaluator_port)) as channel:
        stub = pb2_grpc.EvaluatorStub(channel)
        message = pb2.emptyMessage()
        backend_response = MessageToDict(stub.getSearchSpace(message))

        searchspace = backend_response['components']
        name_of_searchspace = backend_response['nameOfSearchSpace']
        label = stub.getLabel(message)
        visualizer = SearchspaceVisualizer(searchspace, name_of_searchspace, label.name_of_label)
        visualisation = visualizer.get_visualisation()
        response = make_response(jsonify(visualisation))
    response.headers['Access-Control-Allow-Origin'] = '*'
    return response

## Database API - Flask

@app.route("/mongo/currently-running")
def get_current_run():
#     running = True
    if running == True:
        runs = list(runs_collection.find())
        seen_ids = []
        for run in runs:
            if run["run_id"] not in seen_ids:
                seen_ids.append(run["run_id"])
        sorted_runs = [[] for _ in range(len(seen_ids))]
        for run in runs:
            sorted_runs[seen_ids.index(run["run_id"])].append(run)
        i=0
        r_dict= {}
        while i < len(sorted_runs):
            r_dict[seen_ids[i]]=sorted_runs[i]
            i+=1
        higest_run = max(r_dict)
        return dumps(r_dict[higest_run])
    return ""


@app.route("/mongo/all-runs")
def show_mongo():
    try:
        # Find all documents in the "runs" collection
        runs = list(runs_collection.find())

        # Sort the runs in descending order of the run_id field
        runs.sort(key=lambda x: x["run_id"], reverse=True)

        seen_ids = []
        for run in runs:
            if run["run_id"] not in seen_ids:
                seen_ids.append(run["run_id"])

        sorted_runs = [[] for _ in range(len(seen_ids))]
        for run in runs:
            sorted_runs[seen_ids.index(run["run_id"])].append(run)

        i=0
        r_dict= {}
        while i < len(sorted_runs):
            r_dict[seen_ids[i]]=sorted_runs[i]
            i+=1

        if running == True:
            r_dict.popitem()

        return dumps(r_dict)
    except:
        print("no connection to mongo db")
        return("{}")






#delete a run with_run_id()

@app.route("/delete_run", methods=["POST"])
def delete_run():
    content_type = request.headers.get('Content-Type')
    if content_type == 'application/json':
        selected_run_id = request.json
        result = runs_collection.delete_many(selected_run_id)
        print(f"{result.deleted_count} runs deleted")
        response_data = {'message': f"{result.deleted_count} runs deleted"}
        response = make_response(jsonify(response_data), 200)
        response.headers['Content-Type'] = 'application/json'
        return response
    else:
        response_data = {'message': 'Invalid request content type'}
        response = make_response(jsonify(response_data), 400)
        response.headers['Content-Type'] = 'application/json'
        return response


#delete a run with_run_id()
@app.route("/show_run", methods=["POST"])
def show_run():
    content_type = request.headers.get('Content-Type')
    if content_type == 'application/json':
        selected_run_id = request.json
        myquery = selected_run_id
        print(myquery)
        x = runs_collection.find_one(myquery)
        print(x)
        return "Deleted run_id: " + str(selected_run_id)


#home_screen to display all options on the flask side
@app.route("/home")
def info():
    info_text = "<p>Projekt: AutoML</p>" \
                "<p>API-Name: Frontend-API</p>" \
                "<p>Version: v0.0</p>" \
                "<p>Provider: Flask ^2.2.2</p>" \
                "<p>Endpunkte:</p>" \
                "<p>/get-available-controllers</p>" \
                "<p>/get-available-optimizers</p>" \
                "<p>/get-available-evaluators</p>" \
                "<p>/get-controller-config</p>" \
                "<p>/set-controller-config</p>" \
                "<p>/get-optimizer-config</p>" \
                "<p>/set-optimizer-config</p>" \
                "<p>/get-evaluator-config</p>" \
                "<p>/set-evaluator-config</p>" \
                "<p>/get-available-labels</p>"\
                "<p>/set-labels</p>"\
                "<p>/mongo/all-runs</p>"\
                "<p>/run-pipeline</p>"
    return info_text


@app.route("/")
def home():
    return redirect("http://0.0.0.0:"+flask_server_port+"/home", code=302)


if __name__ == "__main__":  # runs the flask server
    app.run(host="0.0.0.0", port=flask_client_port, debug=True)
