import { useEffect, useState } from "react";
import { IconButton, Typography } from "@mui/material";
import KeyboardArrowRightIcon from "@mui/icons-material/KeyboardArrowRight";
import axios from "axios";
import VisualisationModal from "./VisualisationModal";
import {toast} from "react-toastify";

const ShowSearchSpaceButton = ({ searchSpaceDefined, mostRecentRun }) => {
  const [modalIsOpen, setModalIsOpen] = useState(false);
  const [visualisation, setVisualisation] = useState();
  const [fetchingVisualisation, setFetchingVisualisation] = useState(false);
    const getSearchSpaceVisualisation = async () => {
      try {
        const getResponse = await axios.get(
            "http://localhost:" + process.env.REACT_APP_FCP +"/get-searchspace-visualisation");
        setVisualisation(getResponse.data);
        setModalIsOpen(true);
        setFetchingVisualisation(false);
      } catch (postError) {
        toast.error("There was a problem while getting the visualisation of the searchspace, check console for information");
        console.error(postError);
      }
    };
    const handleClick = () => {
        if(!modalIsOpen) {
            getSearchSpaceVisualisation();
            setFetchingVisualisation(true);
        }
    }

  return (
      <>
    <IconButton
      disabled={!searchSpaceDefined}
      onClick={handleClick}
      sx={{
        marginLeft: "8pt",
        marginTop: "6pt",
        float: "right",
        backgroundColor: fetchingVisualisation ? "rgb(112, 128, 144)" : "rgb(50, 205, 50, 0.5)", //todo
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
        SHOW SEARCH SPACE
      </Typography>
    </IconButton>
          { modalIsOpen&&(
              <VisualisationModal
                  visualisation={visualisation}
                  open={modalIsOpen}
                  onSetOpen={setModalIsOpen}
                  mostRecentRun={mostRecentRun}
              />)}
      </>
  );
};

export default ShowSearchSpaceButton;
