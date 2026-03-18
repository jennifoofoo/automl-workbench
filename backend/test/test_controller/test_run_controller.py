import time
import unittest

import grpc

import db.interface_pb2_grpc as interface_pb2_grpc
from controller.python.basic_controller.basic_controller import BasicController
from db.interface_pb2 import PortAddresses, emptyMessage, CandidateRequest, SetUpRequest
from db.interface_pb2_grpc import OptimizerStub
from backend.test import mock_objects
from backend.test.instantiate_components import ComponentInstantiation
from test import random_configurator
from test.mock_objects import MockException
from test.random_configurator import set_random_config

number_of_configurations = 4

class TestRunController(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.flask_server_port = '50050'
        mock = mock_objects.MockObjectHandler(flask_server_port=cls.flask_server_port)
        cls.mock_optimizer, cls.mock_optimizer_port = mock.start_mock_optimizer()
        cls.mock_evaluator, cls.mock_evaluator_port = mock.start_mock_evaluator()
        cls.controllers = ComponentInstantiation().get_configured_controllers()



    def setUp(self):
        self.mock_evaluator.new_test()
        self.mock_optimizer.new_test()

    def test_run_controller(self):
        port_addr = PortAddresses(optimizerPort=self.mock_optimizer_port, evaluatorPort=self.mock_evaluator_port)
        for controller in self.controllers:
            for _ in range(0, number_of_configurations-1):
                random_configurator.set_random_config(controller.getControllerConfig, controller.setControllerConfig, controller.resetControllerConfig)
                with self.subTest(f"run-test for {controller.name}"):
                    self.setUp()
                    reply = controller.runController(port_addr)
                    self.assertTrue(reply, msg="there was no reply for run controller")
                    self.assertTrue(reply.success, f"the controller {controller.name} was not successfull "
                                                   f"in the testing scenario")
                    with self.subTest(f"testing optimizer report of {controller.name}"):
                        self.check_optimizer_call_reports()
                    with self.subTest(f"testing evaluator report of {controller.name}"):
                        self.check_evaluator_call_reports()
            print(f"checked workflow of controller {controller.name}.")

    #@unittest.skip("causes the grpcs to crash")
    def test_run_with_exception(self):
        port_addr = PortAddresses(optimizerPort=self.mock_optimizer_port, evaluatorPort=self.mock_evaluator_port)
        for controller in self.controllers:
            with self.subTest(f"exception in evaluator test for {controller.name}"):
                self.setUp()
                self.mock_evaluator.in_exception_throw_mode = True
                try:
                    reply = controller.runController(port_addr)
                    self.assertTrue(reply, msg=f"there was no reply for run controller {controller.name} ")
                    self.assertTrue(not reply.success, msg=f"The evaluator raised an exception but the controller {controller.name} set the success to true.")
                except MockException:
                    pass    
        self.mock_evaluator.in_exception_throw_mode = False
        port_addr = PortAddresses(optimizerPort=self.mock_optimizer_port, evaluatorPort=self.mock_evaluator_port)
        for controller in self.controllers:
            with self.subTest(f"exception in optimizer test for {controller.name}"):
                self.setUp()
                self.mock_optimizer.in_exception_throw_mode = True
                try:
                    reply = controller.runController(port_addr)
                    self.assertTrue(reply, msg=f"there was no reply for run controller {controller.name}")
                    self.assertTrue(not reply.success, msg=f"The optimizer raised an exception but the controller {controller.name} set the success to true.")
                except MockException:
                    pass
        self.mock_optimizer.in_exception_throw_mode = False
        for controller in self.controllers:
            with self.subTest(f"unsuccessful responses in optimizer test for {controller.name}"):
                self.setUp()
                self.mock_optimizer.in_unsuccessful_mode = True
                reply = controller.runController(port_addr)
                self.assertTrue(reply, msg=f"there was no reply for run controller {controller.name}")
                self.assertTrue(not reply.success, msg=f"The optimizer set up was not successful but the controller {controller.name} set the success to true.")
        # falls nicht die fehlermeldungen weitergeben dann hier checken im report, aber an sich ist es ja auch ... also
        # wird es ja auch abgedeckt also alles entspannt.

    def check_optimizer_call_reports(self):
        reports = self.mock_optimizer.call_reports
        self.assertTrue(reports, msg="the controller did not request candidates.")
        first_call = reports[0]
        with self.subTest(f"first call is set up"):
            self.assertEqual('setUp', first_call.called_method, "The first call should be the set up, "
                                                                "using p.e. request candidates is deprecated")
            msg = (f"In the set up, the controller needs to send the number of candidates, search space, "
                   f"label and optimization functions. The request was: {first_call}, call history: {reports}")
            arg_keys =  self._arguments_in_candidate_request(first_call)
            self.assertIn('searchSpace', arg_keys, msg)
            self.assertIn('label', arg_keys, msg)
            self.assertIn('functions', arg_keys, msg)
        with self.subTest("second call has number of candidates"):
            second_call = reports[1]
            arg_keys = self._arguments_in_candidate_request(second_call)
            self.assertIn('numberOfCandidates', arg_keys, f"no number of candidates in request for candidates {second_call.args}, call history: {reports}")
        for index in range(2, len(reports)):
            calls = reports[index]
            with self.subTest("further calls have evaluation reports"):
                msg = (f"In the third/further request for candidates, the controller needs to send the evaluation report "
                       f"and number of candidates, the call no {index+1} was: {calls}, call history: {reports}")
                self.assertIn('evaluationReport', self._arguments_in_candidate_request(calls), msg)
                self.assertIn('numberOfCandidates', self._arguments_in_candidate_request(calls), msg)
                msg = (f"Sending the search space, label or optimization function again in the second/further request for candidates"
                       f"is not necessary and can be misleading. The optimizer will not change their configuration with an evaluation report present. "
                       f"the request was: {calls}, call history: {reports}")
                self.assertTrue('searchSpace' not in self._arguments_in_candidate_request(calls), msg)
                self.assertTrue('label' not in self._arguments_in_candidate_request(calls), msg)
                self.assertTrue('functions' not in self._arguments_in_candidate_request(calls), msg)
    def _arguments_in_candidate_request(self, call_report: mock_objects.CallReport):
        args = call_report.args
        if len(args) == 1:
            return list(call_report.args[0].keys())

    def check_evaluator_call_reports(self):
        called_methods = [call_report.called_method for call_report in self.mock_evaluator.call_reports]
        msg = f"it seems the controller did not get the search space/label/optimization function from the evaluator"
        self.assertIn('getOptimizationFunction', called_methods, msg)
        self.assertIn('getSearchSpace', called_methods, msg)
        self.assertIn('getLabel', called_methods, msg)
        filtered_called_methods = list(filter(lambda func_name: func_name == 'getOptimizationFunction' or func_name == 'getSearchSpace' or func_name == 'getLabel',
                                     called_methods))
        if len(filtered_called_methods) > 3:
            print(f"[MANUAL CHECK] the controller asked for the search space/label/optimization function more than once in one run, check why (if the evaluator changes the configuration the optimizer will not be able to process at this time).")

    #@unittest.skip("manual test")
    def test_exceptions_are_thrown(self):
        self.mock_optimizer.in_unsuccessful_mode = True
        port_addr = PortAddresses(optimizerPort=self.mock_optimizer_port, evaluatorPort=self.mock_evaluator_port)
        #optimizer_channel = grpc.insecure_channel('localhost:' + str(self.mock_optimizer_port))
        #self.opt_stub = OptimizerStub(optimizer_channel)
        #answer = self.opt_stub.setUp(SetUpRequest())
        #self.mock_optimizer.in_unsuccessful_mode = False
        #answer = self.opt_stub.setUp(SetUpRequest())
        controller = BasicController()
        set_random_config(controller.getControllerConfig, controller.setControllerConfig, controller.resetControllerConfig)
        print(controller.getControllerConfig(emptyMessage()))
        answer = controller.runController(port_addr)
        print(answer.success)

