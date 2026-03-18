import React, { useEffect, useState } from "react";
import { Button, Typography } from "@mui/material";
import axios from "axios";

const SendLabelButton = ({
  label,
  onAllowRunPipeline,
  allowLabel,
  controller,
  evaluator,
  optimizer,
}) => {
  const [labelIsSet, setLabelIsSet] = useState(false);

  useEffect(() => {
    setLabelIsSet(false);
  }, [controller, evaluator, optimizer, label]);

  const sendLabel = async () => {
    try {
      const response = await axios.post(
        "http://localhost:"+ process.env.REACT_APP_FCP +"/set-labels",
          {label}
      );
      console.log(response);
      setLabelIsSet(true);
    } catch (error) {
      console.log(error);
    }
    onAllowRunPipeline(true);
  };

  return (
    <Button
      sx={{
        marginLeft: "8pt",
        marginTop: "6pt",
        float: "right",
        borderRadius: 1,
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        width: "100%",
        color: labelIsSet ? "white" : "black",
        border: "1pt black solid",
        backgroundColor: labelIsSet ?  "rgb(25, 25, 25)" : "rgb(255,255,255)",
        ":hover": { backgroundColor: "rgb(112, 128, 144)" , border:'1pt black solid', color : 'white'},
      }}
      disabled={!allowLabel}
      variant="outlined"
      size="small"
      onClick={sendLabel}
    >
      <Typography p={0}>Set Label</Typography>
    </Button>
  );
};

export default SendLabelButton;
