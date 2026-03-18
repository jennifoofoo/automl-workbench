# Frontend

React-based web interface for configuring and monitoring AutoML runs.

## Tech Stack

- React 18, Material UI, Recharts, vis-network

## Getting Started

```bash
cd frontend
npm install
REACT_APP_FCP=50000 npm start
```

The app opens at [http://localhost:3000](http://localhost:3000).

## Features

- **Configurator** — select datasets, metrics, optimizers, evaluators, and controllers
- **Run Monitor** — real-time visualization of optimization progress
- **Search Space Visualization** — interactive graph of the algorithm search space
