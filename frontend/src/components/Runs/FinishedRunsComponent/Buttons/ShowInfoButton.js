import React, { useState } from "react";
import {
  Box,
  Collapse,
  Divider,
  List,
  ListItem,
  ListItemButton,
  ListItemText,
  ListSubheader,
} from "@mui/material";
import { ExpandLess, ExpandMore } from "@mui/icons-material";

const ShowInfoButton = ({ candidate }) => {
  const [open, setOpen] = useState(false);

  const handleOpen = () => {
    setOpen(!open);
  };

  const roundScores = (score) => {
    return Math.round(score * 10000) / 10000;
  };

  const infoStyle = {
    height: "20px",
    lineHeight: "15px",
    marginTop: "2pt"
  };

  return (
    <Box>
      <Divider />
      <ListItemButton onClick={handleOpen}>
        <ListItemText
          sx={{ fontWeight: "bold" }}
          primary={"Candidate ID: " + candidate[1].candidate_id}
        />
        {open ? <ExpandLess /> : <ExpandMore />}
      </ListItemButton>
      <Collapse in={open} timeout="auto" unmountOnExit>
        <List
          subheader={
            <ListSubheader
              sx={infoStyle}
              component="div"
              id="nested-list-subheader"
            >
              State
            </ListSubheader>
          }
        >
          <ListItem sx={{ paddingTop: "0px" }}>{candidate[1].status}</ListItem>
        </List>

        {Object.entries(candidate[1].scores).map((key, index) => {
          return (
            <List
              key={index}
              subheader={
                <ListSubheader
                  sx={infoStyle}
                  component="div"
                  id="nested-list-subheader"
                >
                  {key[0]}
                </ListSubheader>
              }
            >
              <ListItem sx={{ paddingTop: "0px" }}>
                {roundScores(key[1])}
              </ListItem>
            </List>
          );
        })}
      </Collapse>
    </Box>
  );
};

export default ShowInfoButton;
