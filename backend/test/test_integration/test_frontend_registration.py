import sys
import threading
import unittest
from unittest.mock import patch

import grpc

from backend.flask import flask_server
from backend.optimizer.python.random_optimizer import random_optimizer
from interface_pb2 import emptyMessage
from interface_pb2_grpc import FrontendStub


class TestFrontendRegistration(unittest.TestCase):
    # only for the python components whether they register
    #python_components = instantiate_components.get_python_components()
    #registered_components = None
    #name = "SmacOptimizer"
    #smac_optimizer.main()
    '''
    optimizers.append(smac)
    rand_opt = RandomOptimizer()
    rand_opt.name = "RandomOptimizer"
    optimizers.append(rand_opt)
    sk_eval = sklearn_evaluator_servicer.EvaluatorServicer()
    sk_eval.name = "EvaluatorServicer"
    evaluators.append(sk_eval)
    base_contr = BasicController()
    base_contr.name = "BasicController"
    controllers.append(base_contr)
    hyper_contr = HyperbandController()
    hyper_contr.name = "HyperbandController"
    controllers.append(hyper_contr)
    for component_class in python_components:
        for component in component_class:
            pass

        # okay effektiv was will ich testen. ich will testen ob es klappt dass sie sich anmeldne.
        # gut! was brauche ich dafür!
        # ich muss deren main methoden aufrufen. und dann sollen sie sich damit anmelden. okay cool! machbar!
    '''

def test_default_port():
    flask_server_port = 50050
    testargs = ['prog', '--port', str(flask_server_port)]
    with patch.object(sys, 'argv', testargs):
        flask_server_thread = threading.Thread(target=flask_server.main)
        # quits after main program quits
        flask_server_thread.daemon = True
        flask_server_thread.start()


    testargs = ["prog", "--fsp", str(flask_server_port)]
    with patch.object(sys, 'argv', testargs):
        random_optimizer_thread = threading.Thread(target=random_optimizer.main)
        random_optimizer_thread.start()

    with grpc.insecure_channel("localhost:" + str(flask_server_port)) as channel:
        stub = FrontendStub(channel)
        components_and_ports = stub.sendPorts(emptyMessage())
        registered_components = [component_port_tuple.name for components in components_and_ports for component_port_tuple in components]
        if "RandomOptimizer" not in registered_components:
            raise Exception(f"NOT FOUND :( {components_and_ports}")




if __name__ == '__main__':
    test_default_port()
