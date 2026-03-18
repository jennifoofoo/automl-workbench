#### Configuration of the components
rpc getConfig, setConfig, resetConfig

the frontend fetches the available evaluator, optimizer and controller, the user can decide via dropdown.

via opening the edit button the configuration process begins:
1. rpc get component config is called:
   there are four types of configurable parameters possible to be send:
    1. numerical parameters, either double or integer. they can have a minimum/maximum value (inclusive)
    2. categorical parameters - the categorical domain has to be specified (via String elements), either choose one (value is returned via the stringval field) or choose a subset.
       default values can be sent, but only if they don't already put constraints on other parameters.
   3. upload parameters. be sure to specify the accepted data types (https://developer.mozilla.org/en-US/docs/Web/HTML/Element/input/file#unique_file_type_specifiers). 
   If there is a default data set, send a FileMessage with the name. Neither default nor uploaded data set need to be confirmed by sending the bytecode to the frontend, a FileMessage with the name is sufficient.
1. when the user sets a parameter, this parameter is send to the component via the set component config rpc. The component answers with a success report which includes the updated config (including constraints resulting from the set parameter in p.e. the categorical domain).
2. if a parameter is not set that needs to be set, please use nonSetParameter. Consider using a "none" option for optional categorical parameters.
3. the reset component config rpc resets every parameter (and their constraints)

only once every components parameters are set (no nonSetParameters left) is it possible to start a run.

#### During the run

rpc requestCandidates

after the user starts the run, the controller requests candidates from the optimizer.

it should send the number of candidates, the optimization function, searchspace and the label at the first request,
the following ones only evaluationreport and the number of candidates, but no additional parameters.
