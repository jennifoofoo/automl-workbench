import React, { useEffect, useState } from "react";
import {
  Box,
  Card,
  CardContent,
  Grid,
  IconButton,
  Tooltip,
  Typography,
} from "@mui/material";

import SaveIcon from "@mui/icons-material/Save";
import DeleteIcon from "@mui/icons-material/Delete";
import EditConfigurationButton from "../Buttons/EditConfigurationButton";
import SelectLabelButton from "../Buttons/SelectLabelButton";
import SendConfigurationButton from "../Buttons/SendConfigurationButton";
import SendLabelButton from "../Buttons/SendLabelButton";
import RunPipelineButton from "../Buttons/RunPipelineButton";
import SelectComponentButton from "../Buttons/SelectComponentButton";
import ShowSearchSpaceButton from "../../SearchSpaceVisualisation/ShowSearchSpaceButton";

const Configuration = (props) => {
  const [controller, setController] = useState(
    props.configurations.configuration.controller
  );
  const [optimizer, setOptimizer] = useState(
    props.configurations.configuration.optimizer
  );
  const [evaluator, setEvaluator] = useState(
    props.configurations.configuration.evaluator
  );
  const [label, setLabel] = useState(props.configurations.configuration.label);

  //const [allowLabel, setAllowLabel] = useState(false);

  const [allowRunPipeline, setAllowRunPipeline] = useState(false);

  const [controllerIsSet, setControllerIsSet] = useState(false);
  const [evaluatorIsSet, setEvaluatorIsSet] = useState(false);
  const [optimizerIsSet, setOptimizerIsSet] = useState(false);
  const [allComponentsSet, setAllComponentsSet] = useState(false);

  useEffect(() => {
    setAllowRunPipeline(allComponentsAreSet);
  }, [controllerIsSet, optimizerIsSet, evaluatorIsSet]);

  const deleteConfiguration = (id) => {
    props.onSetConfigurations((prevState) => [
      ...prevState.filter((configuration) => configuration.id !== id),
    ]);
  };

  const saveConfiguration = () => {
    props.onSetConfigurations((prevState) => {
      const newConfigurations = [...prevState];
      newConfigurations[props.index].configuration.controller = controller;
      newConfigurations[props.index].configuration.optimizer = optimizer;
      newConfigurations[props.index].configuration.evaluator = evaluator;
      newConfigurations[props.index].configuration.label = label;
      return newConfigurations;
    });
  };

  const objectIsEmpty = (object) => {
    return Object.keys(object).length === 0;
  }

  const allComponentsAreSet = () => {
    return (controllerIsSet&&optimizerIsSet&&evaluatorIsSet);
  };


  return (
    <Box width="80%" mb={2}>
      <Card sx={{ backgroundColor: "rgba(231,231,231,0.52)" , zIndex: 9999 }} elevation={5}>

        <CardContent>
          {/*Configuration Header*/}
          <Grid container rowSpacing={1} columnSpacing={1}>
            <Grid item xs={8} sm={8} md={8} lg={8} xl={8}>
              <Typography variant="h6" component="div" marginBottom="0px">
                Configuration {props.index + 1}
              </Typography>
            </Grid>

            {/*Save Button*/}
            <Grid item xs={2} sm={2} md={2} lg={2} xl={2}>
              <Tooltip title="Save Configuration" placement="top" arrow>
                <IconButton onClick={saveConfiguration}>
                  <SaveIcon />
                </IconButton>
              </Tooltip>
            </Grid>

            {/*Delete Button*/}
            <Grid item xs={2} sm={2} md={2} lg={2} xl={2}>
              <Tooltip title="Delete Configuration" placement="top" arrow>
                <IconButton onClick={() => deleteConfiguration(props.id)}>
                  <DeleteIcon />
                </IconButton>
              </Tooltip>
            </Grid>

            {/*Controller*/}
            <Grid item xs={10} sm={10} md={10} lg={10} xl={10}>
              <SelectComponentButton
                component={controller}
                onSetComponent={(data) => {
                    setControllerIsSet(false);
                    setController(data);
                    }
                }
                type="controllers"
                label="Controller"
                componentIsSet={controllerIsSet}
              />
            </Grid>
            <Grid item xs={2} sm={2} md={2} lg={2} xl={2}>
              <EditConfigurationButton
                type="controller"
                name={controller.name}
                onSetComponent={setController}
                component={controller}
                port={controller.port}
                onSetComponentIsSet={setControllerIsSet}
              />
            </Grid>

            {/*Optimizer*/}
            <Grid item xs={10} sm={10} md={10} lg={10} xl={10}>
              <SelectComponentButton
                component={optimizer}
                onSetComponent={(data) => {
                   setOptimizerIsSet(false);
                   setOptimizer(data);
                }}
                type="optimizers"
                label="Optimizer"
                componentIsSet={optimizerIsSet}
              />
            </Grid>
            <Grid item xs={2} sm={2} md={2} lg={2} xl={2}>
              <EditConfigurationButton
                type="optimizer"
                name={optimizer.name}
                onSetComponent={setOptimizer}
                port={optimizer.port}
                onSetComponentIsSet={setOptimizerIsSet}
              />
            </Grid>

            {/*Evaluator*/}
            <Grid item xs={10} sm={10} md={10} lg={10} xl={10}>
              <SelectComponentButton
                component={evaluator}
                onSetComponent={(data) => {
                    setEvaluatorIsSet(false);
                    setEvaluator(data);
                }}
                type="evaluators"
                label="Evaluator"
                componentIsSet={evaluatorIsSet}
              />
            </Grid>
            <Grid item xs={2} sm={2} md={2} lg={2} xl={2}>
              <EditConfigurationButton
                type="evaluator"
                name={evaluator.name}
                onSetComponent={setEvaluator}
                port={evaluator.port}
                onSetComponentIsSet={setEvaluatorIsSet}
              />
            </Grid>

            {/*Set Components
            <Grid item xs={12} sm={12} md={12} lg={12} xl={12}>
              <SendConfigurationButton
                onSetAllowLabel={setAllowLabel}
                controller={controller}
                optimizer={optimizer}
                evaluator={evaluator}
                label={label}
                componentsAreSet={allComponentsAreSet}
                allComponentsSet={allComponentsSet}
              />
            </Grid>
            */}

            {/*Label
            <Grid item xs={12} sm={12} md={12} lg={12} xl={12}>
              <SelectLabelButton
                allowSetLabel={allowLabel}
                label={label}
                onSetLabel={setLabel}
                controller={controller}
                optimizer={optimizer}
                evaluator={evaluator}
              />
            </Grid>
            */}

            {/*Send Labels Button
            <Grid item xs={6} sm={6} md={6} lg={6} xl={6}>
              <SendLabelButton
                label={label}
                onAllowRunPipeline={setAllowRunPipeline}
                allowLabel={allowLabel}
                controller={controller}
                optimizer={optimizer}
                evaluator={evaluator}
              />
            </Grid>
            */}

            {/*Run Button*/}
            <Grid item xs={6} sm={6} md={6} lg={6} xl={6}>
              <RunPipelineButton allowRunPipeline={allowRunPipeline} />
            </Grid>
            <Grid item xs={6} sm={6} md={6} lg={6} xl={6}>
               <ShowSearchSpaceButton 
                   searchSpaceDefined={evaluatorIsSet}
                   mostRecentRun={props.mostRecentRun}
               />
            </Grid>
          </Grid>
        </CardContent>
      </Card>
    </Box>
  );
};

export default Configuration;
