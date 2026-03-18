import React, { useEffect, useState } from "react";
import {
  alpha,
  Box,
  Button,
  Divider,
  FormControlLabel,
  FormGroup,
  Grid,
  styled,
  Switch,
  Typography,
} from "@mui/material";
import {
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Legend,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { grey } from "@mui/material/colors";

const CandidateGraph = ({ data, onHandleClose}) => {
  const [run, setRun] = useState();
  const [graphData, setGraphData] = useState([]);
  const [scoreVisabilityViaIndex, setScoreVisabilityViaIndex] = useState(new Array(20).fill(true));
  const [bestScoresAtPoint, setBestScoresAtPoint] = useState([]);
  const [showBestCandidate, setShowBestCandidate] = useState(true);
  const [functionScores, setFunctionScores] = useState([]);

  useEffect(() => {
    setRun(data[1]);
  }, [data]);

  useEffect(() => {
    if (run) {
      loadData();
    }
  }, [run]);

  const closeHandler = () => {
    onHandleClose(false);
  };


  const updateScores = () => {
    if(bestScoresAtPoint.length === graphData.length || !graphData) return;
    else {
      let newBestScores = [graphData[0]];
      for(const candidate of graphData) {
        let bestScoreSoFar = newBestScores[newBestScores.length-1];
        let newBestScore = {...bestScoreSoFar}
        newBestScore.candidate_id = bestScoreSoFar.candidate_id+1
        if(candidate.function_scores.length === 0) {
          newBestScores.push(newBestScore);
        } else if(bestScoreSoFar.function_scores.length === 0) {
          newBestScores.push(candidate);
        } else {
          if(functionScores.length < candidate.function_scores.length) {
            setFunctionScores(candidate.function_scores);
          }
          for(const score of bestScoreSoFar.function_scores){
            newBestScore[score] = (bestScoreSoFar[score] > candidate[score]) ? candidate[score] : bestScoreSoFar[score];
          }
          newBestScores.push(newBestScore);
        }
      }
      newBestScores.shift();
      setBestScoresAtPoint(newBestScores);
    }
  }

  const loadData = () => {
    run.forEach((candidate) => {
      // Check if candidate already exists in graphData
      const candidateExists = graphData.some((data) => data.candidate_id === candidate.candidate_id);
      if (!candidateExists) {
        let newData = {
          candidate_id: candidate.candidate_id,
          end_time: candidate.end_time,
          //relevant to the mapping later
          function_scores: []
        }
        for (let function_name in candidate.scores) {
          newData[function_name] = typeof candidate.scores[function_name] === "number" ? candidate.scores[function_name] : 1;
          newData.function_scores.push(function_name);
        }
        setGraphData((prevGraphData) => [...prevGraphData, newData]);
      }
    });
    updateScores();
  };

  const BlackSwitch = styled(Switch)(({ theme }) => ({
    "& .MuiSwitch-switchBase.Mui-checked": {
      color: grey[900],
      "&:hover": {
        backgroundColor: alpha(grey[900], theme.palette.action.hoverOpacity),
      },
    },
    "& .MuiSwitch-switchBase.Mui-checked + .MuiSwitch-track": {
      backgroundColor: grey[900],
    },
  }));

  const getLineColor = (index) => {
    const colorArray = ["#F21C46", "#DD0C83", "#E67F3C", "#504394", "#049546"];
    index = index >= colorArray.length ? index-colorArray.length : index;
    return colorArray[index];
  }

  return (
    <Box width={"100%"} height={"40rem"}>
      <Grid container width={"100%"} rowSpacing={1} columnSpacing={4}>
        <Grid height={"40rem"} item xs={10} sm={10} md={10} lg={10} xl={10}>
          <ResponsiveContainer height="100%" width="100%">
            <LineChart width={800} height={600} data={showBestCandidate ? bestScoresAtPoint : graphData}>
              <CartesianGrid stroke="#ccc" strokeDasharray="5 5" />
              <XAxis dataKey="candidate_id" />
              <YAxis />
              <Tooltip />
              {(graphData.length > 0)&&
                functionScores.map((functionName, functionIndex) => (
                  scoreVisabilityViaIndex[functionIndex] && (
                    <Line
                        type="monotone"
                        dataKey={functionName}
                        stroke={getLineColor(functionIndex)}
                    />)))
              }
              <Legend />
            </LineChart>
          </ResponsiveContainer>
        </Grid>
        <Grid
          item
          xs={2}
          sm={2}
          md={2}
          lg={2}
          xl={2}
          sx={{
            alignItems: "center",
            justifyContent: "center",
            display: "flex",
            flexDirection: "column",
            height: "100%",
          }}
        >
          <Typography variant="h6">Select Values</Typography>
          <Divider />
          <FormGroup>
            {(graphData.length>0) &&
              functionScores.map((functionName, index) => (
                <FormControlLabel
                    control={
                      <BlackSwitch
                          size="small"
                          checked={scoreVisabilityViaIndex[index]}
                          onChange={() => {
                            const updatedScoreVisability = [...scoreVisabilityViaIndex];
                            updatedScoreVisability[index] = !scoreVisabilityViaIndex[index];
                            setScoreVisabilityViaIndex(updatedScoreVisability);
                            }
                          }
                      />
                    }
                    label= {functionName}
                />
            ))}
            <FormControlLabel
                control={
                  <BlackSwitch
                      size="small"
                      checked={showBestCandidate}
                      onChange={ () => {
                        setShowBestCandidate(!showBestCandidate)
                      }}
                  />
                }
                label="show progress chart" //todo
            />
          </FormGroup>
          <Button
            variant="outlined"
            color="error"
            sx={{ position: "absolute", bottom: "5rem" }}
            onClick={closeHandler}
          >
            Close Graph
          </Button>
        </Grid>
      </Grid>
    </Box>
  );
};

export default CandidateGraph;
