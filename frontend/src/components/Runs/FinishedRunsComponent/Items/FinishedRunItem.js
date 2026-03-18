import React, { useState } from "react";
import {
  Box,
  Button,
  Card,
  CardActions,
  CardContent,
  Collapse,
  Grid,
  List,
  ListItemButton,
  ListItemText,
  ListSubheader,
  Typography,
} from "@mui/material";

import { ExpandLess, ExpandMore } from "@mui/icons-material";
import ShowInfoButton from "../Buttons/ShowInfoButton";
import GraphModal from "../../../RechartsGraph/GraphModal";
import axios from "axios";

const FinishedRunItem = ({ run, onFetchRuns }) => {
  const [open, setOpen] = useState(false);
  const [graphOpen, setGraphOpen] = useState(false);
  const [runID] = useState(parseFloat(run[0]));

  function toDateTime(secs) {
    let t = new Date(1970, 0, 1); // Epoch
    t.setSeconds(secs);
    return t;
  }

  const handleDeleteRun = async () => {
    try {
      let run_id=runID;
      const response = await axios.post("http://localhost:"+process.env.REACT_APP_FCP+"/delete_run", {
        run_id
      });
      onFetchRuns();
      console.log(response);
    } catch (error) {
      onFetchRuns();
      console.log(error);
    }
  };

  const handleClick = () => {
    setOpen(!open);
  };

  const handleOpenGraph = () => {
    setGraphOpen(true);
  };

  return (
    <Box width="80%" paddingBottom={0}>
      <Card
        // variant='outlined'
        elevation={5}
        sx={{
          backgroundColor: "rgba(231,231,231,0.52)",
          borderRadius: "4pt",
          padding: "0pt",
          margin: "0pt",
        }}
      >
        <CardContent
          sx={{ margin: "0pt", padding: "6pt", paddingBottom: "0pt" }}
        >
          <Grid container rowSpacing={1} columnSpacing={1}>
            {/*List*/}
            <Grid item xs={12} sm={12} md={12} lg={12} xl={12}>
              <List
                sx={{
                  width: "100%",
                  maxWidth: 360,
                  bgcolor: "background.paper",
                  borderRadius: "6pt",
                }}
                subheader={
                  <ListSubheader
                    component="div"
                    id="nested-list-subheader"
                    sx={{ borderRadius: "4pt" }}
                  >
                    {"Started: " + toDateTime(run[0]).toLocaleString()}
                  </ListSubheader>
                }
              >
                {/*Header*/}
                <Box>
                  <Typography sx={{ fontWeight: "bold", marginLeft: "12pt" }}>
                    {"RunID: "}
                  </Typography>
                  <ListItemButton onClick={handleClick}>
                    <ListItemText primary={run[0]} />
                    {open ? <ExpandLess /> : <ExpandMore />}
                  </ListItemButton>
                </Box>

                {/*ListItems => Candidates*/}
                {Object.entries(run[1]).map((key, index) => {
                  return (
                    <Collapse
                      key={index}
                      in={open}
                      timeout="auto"
                      unmountOnExit
                    >
                      <ShowInfoButton key={index} candidate={key} />
                    </Collapse>
                  );
                })}
              </List>
            </Grid>
            <Grid item xs={12} sm={12} md={12} lg={12} xl={12}>
              <CardActions
                sx={{
                  margin: "0pt",
                  paddingBottom: "0pt",
                  display: "flex",
                  justifyContent: "center",
                }}
              >
                <Grid item xs={6} sm={6} md={6} lg={6} xl={6}>
                  <Button
                    onClick={handleDeleteRun}
                    sx={{ width: "100%" }}
                    variant="outlined"
                    color="error"
                    size="small"
                  >
                    Delete
                  </Button>
                </Grid>
                <Grid item xs={6} sm={6} md={6} lg={6} xl={6}>
                  <Button
                    width={"100%"}
                    size="small"
                    variant="outlined"
                    onClick={handleOpenGraph}
                    sx={{
                      color: "#191919",
                      borderColor: "#191919",
                      width: "100%",
                      backgroundColor: "#FFFFFF",
                      "&:hover": { borderColor: "#191919" },
                    }}
                  >
                    Graph
                  </Button>
                </Grid>
                <GraphModal
                  graphOpen={graphOpen}
                  onSetGraphOpen={setGraphOpen}
                  run={run}
                />
              </CardActions>
            </Grid>
          </Grid>
        </CardContent>
      </Card>
    </Box>
  );
};

export default FinishedRunItem;
