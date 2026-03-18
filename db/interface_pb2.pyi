from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Candidate(_message.Message):
    __slots__ = ["componentDescription", "shareOfTrainingInstances", "id"]
    COMPONENTDESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    SHAREOFTRAININGINSTANCES_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    componentDescription: str
    shareOfTrainingInstances: float
    id: int
    def __init__(self, componentDescription: _Optional[str] = ..., shareOfTrainingInstances: _Optional[float] = ..., id: _Optional[int] = ...) -> None: ...

class Function(_message.Message):
    __slots__ = ["name", "result"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RESULT_FIELD_NUMBER: _ClassVar[int]
    name: str
    result: float
    def __init__(self, name: _Optional[str] = ..., result: _Optional[float] = ...) -> None: ...

class EvaluationData(_message.Message):
    __slots__ = ["candidate", "function", "id", "evaluationStatus", "errorDescription", "startTime", "endTime"]
    class status(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = []
        NOT_SPECIFIED: _ClassVar[EvaluationData.status]
        SUCCESSFUL: _ClassVar[EvaluationData.status]
        TIMEOUT: _ClassVar[EvaluationData.status]
        CRASH_ONCONSTRUCTION: _ClassVar[EvaluationData.status]
        CRASH_ONFIT: _ClassVar[EvaluationData.status]
    NOT_SPECIFIED: EvaluationData.status
    SUCCESSFUL: EvaluationData.status
    TIMEOUT: EvaluationData.status
    CRASH_ONCONSTRUCTION: EvaluationData.status
    CRASH_ONFIT: EvaluationData.status
    CANDIDATE_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    EVALUATIONSTATUS_FIELD_NUMBER: _ClassVar[int]
    ERRORDESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    STARTTIME_FIELD_NUMBER: _ClassVar[int]
    ENDTIME_FIELD_NUMBER: _ClassVar[int]
    candidate: Candidate
    function: _containers.RepeatedCompositeFieldContainer[Function]
    id: int
    evaluationStatus: EvaluationData.status
    errorDescription: str
    startTime: str
    endTime: str
    def __init__(self, candidate: _Optional[_Union[Candidate, _Mapping]] = ..., function: _Optional[_Iterable[_Union[Function, _Mapping]]] = ..., id: _Optional[int] = ..., evaluationStatus: _Optional[_Union[EvaluationData.status, str]] = ..., errorDescription: _Optional[str] = ..., startTime: _Optional[str] = ..., endTime: _Optional[str] = ...) -> None: ...

class EvaluationReport(_message.Message):
    __slots__ = ["report"]
    REPORT_FIELD_NUMBER: _ClassVar[int]
    report: _containers.RepeatedCompositeFieldContainer[EvaluationData]
    def __init__(self, report: _Optional[_Iterable[_Union[EvaluationData, _Mapping]]] = ...) -> None: ...

class Candidates(_message.Message):
    __slots__ = ["candidate", "runId"]
    CANDIDATE_FIELD_NUMBER: _ClassVar[int]
    RUNID_FIELD_NUMBER: _ClassVar[int]
    candidate: _containers.RepeatedCompositeFieldContainer[Candidate]
    runId: float
    def __init__(self, candidate: _Optional[_Iterable[_Union[Candidate, _Mapping]]] = ..., runId: _Optional[float] = ...) -> None: ...

class SetUpRequest(_message.Message):
    __slots__ = ["searchSpace", "label", "functions", "evaluatorPort", "optimizerPort", "datasetinfo", "number_of_warm_starting_candidates", "components_mode"]
    SEARCHSPACE_FIELD_NUMBER: _ClassVar[int]
    LABEL_FIELD_NUMBER: _ClassVar[int]
    FUNCTIONS_FIELD_NUMBER: _ClassVar[int]
    EVALUATORPORT_FIELD_NUMBER: _ClassVar[int]
    OPTIMIZERPORT_FIELD_NUMBER: _ClassVar[int]
    DATASETINFO_FIELD_NUMBER: _ClassVar[int]
    NUMBER_OF_WARM_STARTING_CANDIDATES_FIELD_NUMBER: _ClassVar[int]
    COMPONENTS_MODE_FIELD_NUMBER: _ClassVar[int]
    searchSpace: SearchSpace
    label: Label
    functions: OptimizationFunction
    evaluatorPort: int
    optimizerPort: int
    datasetinfo: DatasetInfo
    number_of_warm_starting_candidates: int
    components_mode: str
    def __init__(self, searchSpace: _Optional[_Union[SearchSpace, _Mapping]] = ..., label: _Optional[_Union[Label, _Mapping]] = ..., functions: _Optional[_Union[OptimizationFunction, _Mapping]] = ..., evaluatorPort: _Optional[int] = ..., optimizerPort: _Optional[int] = ..., datasetinfo: _Optional[_Union[DatasetInfo, _Mapping]] = ..., number_of_warm_starting_candidates: _Optional[int] = ..., components_mode: _Optional[str] = ...) -> None: ...

class CandidateRequest(_message.Message):
    __slots__ = ["numberOfCandidates", "searchSpace", "label", "functions", "evaluationReport"]
    NUMBEROFCANDIDATES_FIELD_NUMBER: _ClassVar[int]
    SEARCHSPACE_FIELD_NUMBER: _ClassVar[int]
    LABEL_FIELD_NUMBER: _ClassVar[int]
    FUNCTIONS_FIELD_NUMBER: _ClassVar[int]
    EVALUATIONREPORT_FIELD_NUMBER: _ClassVar[int]
    numberOfCandidates: int
    searchSpace: SearchSpace
    label: Label
    functions: OptimizationFunction
    evaluationReport: EvaluationReport
    def __init__(self, numberOfCandidates: _Optional[int] = ..., searchSpace: _Optional[_Union[SearchSpace, _Mapping]] = ..., label: _Optional[_Union[Label, _Mapping]] = ..., functions: _Optional[_Union[OptimizationFunction, _Mapping]] = ..., evaluationReport: _Optional[_Union[EvaluationReport, _Mapping]] = ...) -> None: ...

class SearchSpaceRequest(_message.Message):
    __slots__ = ["searchSpace", "mode"]
    SEARCHSPACE_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    searchSpace: SearchSpace
    mode: str
    def __init__(self, searchSpace: _Optional[_Union[SearchSpace, _Mapping]] = ..., mode: _Optional[str] = ...) -> None: ...

class OptimizationFunction(_message.Message):
    __slots__ = ["optimizationFunctions"]
    OPTIMIZATIONFUNCTIONS_FIELD_NUMBER: _ClassVar[int]
    optimizationFunctions: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, optimizationFunctions: _Optional[_Iterable[str]] = ...) -> None: ...

class EvaluatorConfigOptions(_message.Message):
    __slots__ = ["configuration"]
    CONFIGURATION_FIELD_NUMBER: _ClassVar[int]
    configuration: str
    def __init__(self, configuration: _Optional[str] = ...) -> None: ...

class ConfigurableParameter(_message.Message):
    __slots__ = ["name", "paramType", "intValue", "doubleVal", "stringval", "subSet", "nonSetParameter", "min", "max", "catDomain", "acceptedFileTypes"]
    class type(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = []
        NOT_SPECIFIED: _ClassVar[ConfigurableParameter.type]
        INTEGER: _ClassVar[ConfigurableParameter.type]
        SUBSET: _ClassVar[ConfigurableParameter.type]
        CATEGORICAL: _ClassVar[ConfigurableParameter.type]
        DOUBLE: _ClassVar[ConfigurableParameter.type]
        STRING: _ClassVar[ConfigurableParameter.type]
        UPLOAD: _ClassVar[ConfigurableParameter.type]
    NOT_SPECIFIED: ConfigurableParameter.type
    INTEGER: ConfigurableParameter.type
    SUBSET: ConfigurableParameter.type
    CATEGORICAL: ConfigurableParameter.type
    DOUBLE: ConfigurableParameter.type
    STRING: ConfigurableParameter.type
    UPLOAD: ConfigurableParameter.type
    NAME_FIELD_NUMBER: _ClassVar[int]
    PARAMTYPE_FIELD_NUMBER: _ClassVar[int]
    INTVALUE_FIELD_NUMBER: _ClassVar[int]
    DOUBLEVAL_FIELD_NUMBER: _ClassVar[int]
    STRINGVAL_FIELD_NUMBER: _ClassVar[int]
    SUBSET_FIELD_NUMBER: _ClassVar[int]
    NONSETPARAMETER_FIELD_NUMBER: _ClassVar[int]
    MIN_FIELD_NUMBER: _ClassVar[int]
    MAX_FIELD_NUMBER: _ClassVar[int]
    CATDOMAIN_FIELD_NUMBER: _ClassVar[int]
    ACCEPTEDFILETYPES_FIELD_NUMBER: _ClassVar[int]
    name: str
    paramType: ConfigurableParameter.type
    intValue: int
    doubleVal: float
    stringval: str
    subSet: SubSet
    nonSetParameter: emptyMessage
    min: NumericalValue
    max: NumericalValue
    catDomain: CategoricalDomain
    acceptedFileTypes: str
    def __init__(self, name: _Optional[str] = ..., paramType: _Optional[_Union[ConfigurableParameter.type, str]] = ..., intValue: _Optional[int] = ..., doubleVal: _Optional[float] = ..., stringval: _Optional[str] = ..., subSet: _Optional[_Union[SubSet, _Mapping]] = ..., nonSetParameter: _Optional[_Union[emptyMessage, _Mapping]] = ..., min: _Optional[_Union[NumericalValue, _Mapping]] = ..., max: _Optional[_Union[NumericalValue, _Mapping]] = ..., catDomain: _Optional[_Union[CategoricalDomain, _Mapping]] = ..., acceptedFileTypes: _Optional[str] = ...) -> None: ...

class FileUploadMessage(_message.Message):
    __slots__ = ["chunk", "name"]
    CHUNK_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    chunk: bytes
    name: str
    def __init__(self, chunk: _Optional[bytes] = ..., name: _Optional[str] = ...) -> None: ...

class CategoricalDomain(_message.Message):
    __slots__ = ["catValues"]
    CATVALUES_FIELD_NUMBER: _ClassVar[int]
    catValues: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, catValues: _Optional[_Iterable[str]] = ...) -> None: ...

class NumericalValue(_message.Message):
    __slots__ = ["intValue", "doubleValue"]
    INTVALUE_FIELD_NUMBER: _ClassVar[int]
    DOUBLEVALUE_FIELD_NUMBER: _ClassVar[int]
    intValue: int
    doubleValue: float
    def __init__(self, intValue: _Optional[int] = ..., doubleValue: _Optional[float] = ...) -> None: ...

class ConfigOptions(_message.Message):
    __slots__ = ["parameters"]
    PARAMETERS_FIELD_NUMBER: _ClassVar[int]
    parameters: _containers.RepeatedCompositeFieldContainer[ConfigurableParameter]
    def __init__(self, parameters: _Optional[_Iterable[_Union[ConfigurableParameter, _Mapping]]] = ...) -> None: ...

class SuccessReport(_message.Message):
    __slots__ = ["success", "errorDescription", "updatedConfigOptions"]
    SUCCESS_FIELD_NUMBER: _ClassVar[int]
    ERRORDESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    UPDATEDCONFIGOPTIONS_FIELD_NUMBER: _ClassVar[int]
    success: bool
    errorDescription: str
    updatedConfigOptions: ConfigOptions
    def __init__(self, success: bool = ..., errorDescription: _Optional[str] = ..., updatedConfigOptions: _Optional[_Union[ConfigOptions, _Mapping]] = ...) -> None: ...

class PortAddresses(_message.Message):
    __slots__ = ["optimizerPort", "evaluatorPort", "metalearnerPort"]
    OPTIMIZERPORT_FIELD_NUMBER: _ClassVar[int]
    EVALUATORPORT_FIELD_NUMBER: _ClassVar[int]
    METALEARNERPORT_FIELD_NUMBER: _ClassVar[int]
    optimizerPort: int
    evaluatorPort: int
    metalearnerPort: int
    def __init__(self, optimizerPort: _Optional[int] = ..., evaluatorPort: _Optional[int] = ..., metalearnerPort: _Optional[int] = ...) -> None: ...

class PortSignIn(_message.Message):
    __slots__ = ["moduleName", "componentClass", "modulePort"]
    class ComponentClass(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = []
        NOT_SPECIFIED: _ClassVar[PortSignIn.ComponentClass]
        EVALUATOR: _ClassVar[PortSignIn.ComponentClass]
        OPTIMIZER: _ClassVar[PortSignIn.ComponentClass]
        CONTROLLER: _ClassVar[PortSignIn.ComponentClass]
        FRONTEND: _ClassVar[PortSignIn.ComponentClass]
        METALEARNER: _ClassVar[PortSignIn.ComponentClass]
    NOT_SPECIFIED: PortSignIn.ComponentClass
    EVALUATOR: PortSignIn.ComponentClass
    OPTIMIZER: PortSignIn.ComponentClass
    CONTROLLER: PortSignIn.ComponentClass
    FRONTEND: PortSignIn.ComponentClass
    METALEARNER: PortSignIn.ComponentClass
    MODULENAME_FIELD_NUMBER: _ClassVar[int]
    COMPONENTCLASS_FIELD_NUMBER: _ClassVar[int]
    MODULEPORT_FIELD_NUMBER: _ClassVar[int]
    moduleName: str
    componentClass: PortSignIn.ComponentClass
    modulePort: int
    def __init__(self, moduleName: _Optional[str] = ..., componentClass: _Optional[_Union[PortSignIn.ComponentClass, str]] = ..., modulePort: _Optional[int] = ...) -> None: ...

class emptyMessage(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class SearchSpace(_message.Message):
    __slots__ = ["nameOfSearchSpace", "components"]
    NAMEOFSEARCHSPACE_FIELD_NUMBER: _ClassVar[int]
    COMPONENTS_FIELD_NUMBER: _ClassVar[int]
    nameOfSearchSpace: str
    components: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, nameOfSearchSpace: _Optional[str] = ..., components: _Optional[_Iterable[str]] = ...) -> None: ...

class Label(_message.Message):
    __slots__ = ["name_of_label"]
    NAME_OF_LABEL_FIELD_NUMBER: _ClassVar[int]
    name_of_label: str
    def __init__(self, name_of_label: _Optional[str] = ...) -> None: ...

class Labels(_message.Message):
    __slots__ = ["names_of_labels"]
    NAMES_OF_LABELS_FIELD_NUMBER: _ClassVar[int]
    names_of_labels: _containers.RepeatedCompositeFieldContainer[Label]
    def __init__(self, names_of_labels: _Optional[_Iterable[_Union[Label, _Mapping]]] = ...) -> None: ...

class SubSet(_message.Message):
    __slots__ = ["element"]
    ELEMENT_FIELD_NUMBER: _ClassVar[int]
    element: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, element: _Optional[_Iterable[str]] = ...) -> None: ...

class PortNameSet(_message.Message):
    __slots__ = ["componentName", "port"]
    COMPONENTNAME_FIELD_NUMBER: _ClassVar[int]
    PORT_FIELD_NUMBER: _ClassVar[int]
    componentName: str
    port: int
    def __init__(self, componentName: _Optional[str] = ..., port: _Optional[int] = ...) -> None: ...

class PortLists(_message.Message):
    __slots__ = ["evaluators", "optimizers", "controllers", "metalearners"]
    EVALUATORS_FIELD_NUMBER: _ClassVar[int]
    OPTIMIZERS_FIELD_NUMBER: _ClassVar[int]
    CONTROLLERS_FIELD_NUMBER: _ClassVar[int]
    METALEARNERS_FIELD_NUMBER: _ClassVar[int]
    evaluators: _containers.RepeatedCompositeFieldContainer[PortNameSet]
    optimizers: _containers.RepeatedCompositeFieldContainer[PortNameSet]
    controllers: _containers.RepeatedCompositeFieldContainer[PortNameSet]
    metalearners: _containers.RepeatedCompositeFieldContainer[PortNameSet]
    def __init__(self, evaluators: _Optional[_Iterable[_Union[PortNameSet, _Mapping]]] = ..., optimizers: _Optional[_Iterable[_Union[PortNameSet, _Mapping]]] = ..., controllers: _Optional[_Iterable[_Union[PortNameSet, _Mapping]]] = ..., metalearners: _Optional[_Iterable[_Union[PortNameSet, _Mapping]]] = ...) -> None: ...

class KeyValuePair(_message.Message):
    __slots__ = ["key", "value"]
    KEY_FIELD_NUMBER: _ClassVar[int]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    key: str
    value: str
    def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

class DatasetInfo(_message.Message):
    __slots__ = ["keyValuePair"]
    KEYVALUEPAIR_FIELD_NUMBER: _ClassVar[int]
    keyValuePair: _containers.RepeatedCompositeFieldContainer[KeyValuePair]
    def __init__(self, keyValuePair: _Optional[_Iterable[_Union[KeyValuePair, _Mapping]]] = ...) -> None: ...
