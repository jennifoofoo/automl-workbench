import React, { useEffect, useState } from "react";
import { Box, Paper, Stack, Typography } from "@mui/material";
import FinishedRunItem from "../Items/FinishedRunItem";
import axios from "axios";

const FinishedRunsContainer = () => {
  const [refreshDatabase, setRefreshDatabase] = useState(false);
  const [finishedRuns, setFinishedRuns] = useState([]);

  useEffect(() => {
    fetchMongoAllRuns();
    const interval = setInterval(() => {
      setRefreshDatabase(!refreshDatabase);
    }, 5000);
    return () => clearInterval(interval);
  }, [refreshDatabase]);

  // fetches the API and opens the modal with json content
  const fetchMongoAllRuns = () => {
    let url = "http://localhost:"+process.env.REACT_APP_FCP+"/mongo/all-runs";
    try {
      axios.get(url).then((jsonResponse) => {
        if (Object.keys(jsonResponse.data).length === 0) {
          setFinishedRuns();
        } else {
          setFinishedRuns(jsonResponse.data);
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
            Finished Runs
          </Typography>
        </Box>
        {finishedRuns &&
          Object.entries(finishedRuns).map((run) => {
            return (
              <FinishedRunItem
                key={run[0]}
                run={run}
                onFetchRuns={fetchMongoAllRuns}
              />
            );
          })}
        {!finishedRuns && (
          <Typography mt={2} color="#4B4E6D" style={{ fontWeight: "bold" }}>
            No runs stored in your database.
          </Typography>
        )}
      </Stack>
    </Paper>
  );
};

export default FinishedRunsContainer;
