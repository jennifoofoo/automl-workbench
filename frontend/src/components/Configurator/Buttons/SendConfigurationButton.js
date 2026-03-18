import React, { useEffect, useState } from "react";
import { Button, Typography } from "@mui/material";
import axios from "axios";

const SendConfigurationButton = (props) => {
  const [configIsSet, setConfigIsSet] = useState(false);
  useEffect(() => {
    setConfigIsSet(false);
  }, [props.controller, props.evaluator, props.optimizer]);

  const sendConfigData = async () => {
    let url = "http://localhost:"+ process.env.REACT_APP_FCP +"/set-controller-config";
    try {
      const response = await axios.post(url, props.controller.config);
      console.log(response);
    } catch (error) {
      console.error(error);
    }
    url = "http://localhost:"+ process.env.REACT_APP_FCP +"/set-optimizer-config";
    try {
      const response = await axios.post(url, props.optimizer.config);
      console.log(response);
    } catch (error) {
      console.error(error);
    }
    url = "http://localhost:"+ process.env.REACT_APP_FCP +"/set-evaluator-config";
    try {
      const response = await axios.post(url, props.evaluator.config);
      console.log(response);
      setConfigIsSet(true);
      props.onSetAllowLabel(true);
    } catch (error) {
      console.error(error);
    }
  };

  return (
    <>
      {/*<Button onClick={() => setConfigIsSet(!configIsSet)}>Change Style</Button>*/}
      <Button
        disabled={!props.allComponentsSet}
        sx={{
          marginTop: "6pt",
          width: "100%",
          color: configIsSet ? "white" : "black",
          border: "1pt black solid",
          backgroundColor: configIsSet ? "rgb(25, 25, 25)" : "rgb(255,255,255)",
          marginBottom: "0pt",
          ":hover": {
            backgroundColor: "rgb(112, 128, 144)",
            border: "1pt black solid",
            color: "white",
          },
        }}
        variant="outlined"
        onClick={sendConfigData}
      >
        <Typography p={0}>Set Components</Typography>
      </Button>
    </>
  );
};

export default SendConfigurationButton;
