import React from "react";
import {
  AppBar,
  IconButton,
  Stack,
  Toolbar,
  Typography,
} from "@mui/material";
import { DirectionsRun, Home, Nightlife } from "@mui/icons-material";
import { Link } from "react-router-dom";

const MuiNavbar = () => {
  return (
    <AppBar position="static" sx={{ backgroundColor: "#191919" }}>
      <Toolbar>

        {/*Branding*/}
        <IconButton size="large" edge="start" color="inherit" aria-label="logo">
          <Nightlife />
        </IconButton>
        <Typography variant="h6" component="div">
          DataDancer
        </Typography>

        {/*Links*/}
        <Stack pl={4} spacing={3} direction="row">
          <Link to="/" underline="none">
            <IconButton sc={{ color: "white" }}>
              <Home sx={{ color: "white" }} />
            </IconButton>
          </Link>

          {/*<Link to="/login">*/}
          {/*  <IconButton>*/}
          {/*    <DirectionsRun sx={{ color: "white" }} />*/}
          {/*  </IconButton>*/}
          {/*</Link>*/}
        </Stack>

      </Toolbar>
    </AppBar>
  );
};

export default MuiNavbar;
