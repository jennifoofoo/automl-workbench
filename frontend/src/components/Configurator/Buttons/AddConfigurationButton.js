import React from "react";
import { Card, IconButton } from "@mui/material";
import ControlPointIcon from "@mui/icons-material/ControlPoint";

const AddConfigurationButton = (props) => {
  const addConfiguration = () => {
    props.onAddConfiguration((prevState) => [
      ...prevState,
      {
        id: Date.now(),
        configuration: {
          controller: { name: "", port: 0, config: {} },
          optimizer: { name: "", port: 0, config: {} },
          evaluator: { name: "", port: 0, config: {} },
        },
      },
    ]);
  };

  return (
    <Card
      onClick={addConfiguration}
      sx={{
        backgroundColor: "rgba(231,231,231,0.52)",
        width: "80%",
        alignItems: "center",
        display: "flex",
        ":hover": { backgroundColor: "rgb(112, 128, 144, 0.5)" },
        justifyContent: "center",
      }}
    >
      <IconButton
        size="large"
        sx={{
          transform: "scale(1.2)",
          alignSelf: "center",
          pointerEvents: "none",
        }}
      >
        <ControlPointIcon />
      </IconButton>
    </Card>
  );
};

export default AddConfigurationButton;
