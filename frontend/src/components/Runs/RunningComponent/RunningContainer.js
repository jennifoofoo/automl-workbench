import React, { useEffect, useState } from "react";
import { Box, Paper, Stack, Typography } from "@mui/material";
import axios from "axios";
import FinishedRunItem from "../FinishedRunsComponent/Items/FinishedRunItem";

const RunningContainer = ({onSetMostRecentRun}) => {
  const [refreshDatabase, setRefreshDatabase] = useState(false);
  const [currentRun, setCurrentRun] = useState();

  useEffect(() => {
    fetchMongoAllRuns();
    const interval = setInterval(() => {
      setRefreshDatabase(!refreshDatabase);
    }, 5000);
    return () => clearInterval(interval);
  }, [refreshDatabase]);

  // fetches the API and opens the modal with json content
  const fetchMongoAllRuns = () => {
    let url = "http://localhost:"+process.env.REACT_APP_FCP+"/mongo/currently-running";
    try {
      axios.get(url).then((jsonResponse) => {
        if (jsonResponse.data === "") {
          setCurrentRun();
        } else {
          setCurrentRun([jsonResponse.data[0].run_id, jsonResponse.data]);
          onSetMostRecentRun([jsonResponse.data[0].run_id, jsonResponse.data]);
        }
      });
    } catch (error) {
      console.error(error);
    }
  };

  return (
    <Paper
      elevation={5}
      sx={{ width: "90%", paddingBottom: "16pt", marginBottom: "16pt" }}
    >
      <Stack direction="column" spacing={2} alignItems="center">
        <Box>
          <Typography
            mt={2}
            variant="h5"
            color="#4B4E6D"
            style={{ fontWeight: "bold" }}
          >
            Currently Running
          </Typography>
        </Box>
        {currentRun && <FinishedRunItem key={"testest"} run={currentRun} />}
        {!currentRun && (
          <Typography
            mt={2}
            color="#4B4E6D"
            style={{ fontWeight: "bold" }}
          >
            Currently no runs active.
          </Typography>
        )}
      </Stack>
    </Paper>
  );
};

export default RunningContainer;
