import React from "react";
import { Box, Button, Modal } from "@mui/material";
import CandidateGraph from "./CandidateGraph";

const GraphModal = ({ graphOpen, onSetGraphOpen, run }) => {
  const handleClose = () => {
    onSetGraphOpen(false);
  };

  // const isObject = (objValue) => {
  //   return (
  //     objValue &&
  //     typeof objValue === "object" &&
  //     objValue.constructor === Object
  //   );
  // };

  const style = {
    position: "absolute",
    top: "50%",
    left: "50%",
    transform: "translate(-50%, -50%)",
    width: "85%",
    height: "7-%",
    backgroundColor: "RGB(242, 242, 242)",
    boxShadow: 24,
    p: 4,
    border: "1px solid #000",
    borderRadius: "8pt",
    overflowX: "auto",
    display: "flex",
    flexDirection: "column",
    overflow: "hidden",
    overflowY: "scroll",
  };

  // if (!props.modalContent) {
  //   return;
  // }

  return (
    <Modal display={"false"} open={graphOpen} onClose={handleClose}>
      <Box sx={style}>
        <CandidateGraph onHandleClose={handleClose} data={run}/>
        {/*<Button onClick={handleClose}>Close Graph</Button>*/}
      </Box>
    </Modal>
  );
};

export default GraphModal;
