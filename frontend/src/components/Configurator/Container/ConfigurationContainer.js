import React, { useState } from "react";
import { Box,Paper, Stack, Typography } from "@mui/material";

import Configuration from "../Configuration/Configuration";
import AddConfigurationButton from "../Buttons/AddConfigurationButton";

const ConfigurationContainer = ({mostRecentRun}) => {
  const [configurations, setConfigurations] = useState([
    {
      id: Date.now(),
      configuration: {
        controller: { name: "", port: 0, config: {}, type: "controller" },
        optimizer: { name: "", port: 0, config: {}, type: "optimizer" },
        evaluator: { name: "", port: 0, config: {}, type: "evaluator" },
        label: "",
      },
    },
  ]);

  return (
    <Paper
      elevation={5}
      sx={{ width: "90%", paddingBottom: "16pt", marginBottom: "16pt" }}
    >
      {/*<Button*/}
      {/*  onClick={() => {*/}
      {/*    console.log(configurations);*/}
      {/*  }}*/}
      {/*>*/}
      {/*  Log*/}
      {/*</Button>*/}
      <Stack direction="column" spacing={2} alignItems="center">
        <Box>
          <Typography
            mt={2}
            variant="h5"
            color="#4B4E6D"
            style={{ fontWeight: "bold" }}
          >
            Configure Components
          </Typography>
        </Box>
        {configurations.map((configurations, index) => {
          return (
            <Configuration
              key={index}
              index={index}
              id={configurations.id}
              configurations={configurations}
              onSetConfigurations={setConfigurations}
              mostRecentRun={mostRecentRun}
            />
          );
        })}
        <AddConfigurationButton onAddConfiguration={setConfigurations} />
      </Stack>
    </Paper>
  );
};

export default ConfigurationContainer;
