import React from "react";
import { IconButton, Typography } from "@mui/material";
import KeyboardArrowRightIcon from "@mui/icons-material/KeyboardArrowRight";
import axios from "axios";

const RunPipelineButton = ({ allowRunPipeline }) => {
  const startNewRun = () => {
    try {
      axios.get("http://localhost:"+ process.env.REACT_APP_FCP +"/run-pipeline").then((jsonResponse) => {
        console.log(jsonResponse.data);
      });
    } catch (error) {
      console.error(error);
    }
  };

  return (
    <IconButton
      disabled={!allowRunPipeline}
      onClick={startNewRun}
      sx={{
        marginLeft: "8pt",
        marginTop: "6pt",
        float: "right",
        backgroundColor: "rgb(50, 205, 50, 0.5)",
        borderRadius: 1,
        width: "100%",
        color: "black",
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        ":hover": {
          backgroundColor: "rgb(112, 128, 144)",
          border: "1pt black solid",
          color: "white",
        },
      }}
      variant="contained"
      size="small"
    >
      <Typography p={0} style={{ marginRight: "8pt" }}>
        RUN
      </Typography>
      <KeyboardArrowRightIcon sx={{ transform: "scale(1.3)" }} />
    </IconButton>
  );
};

export default RunPipelineButton;
