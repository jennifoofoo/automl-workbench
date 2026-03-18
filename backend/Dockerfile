FROM ubuntu:23.04
RUN apt-get update && apt-get install -y \
    sudo \
    curl \
    git \
    net-tools \
    npm \
    nodejs \
    python3.11 \
    python3-pip \
    python3-setuptools \
    python3.11-venv \
    wget
USER ubuntu
WORKDIR /home/ubuntu
RUN pip install "poetry==1.3.2"
RUN echo "export PATH=$PATH:/home/ubuntu/.local/bin" >> ~/.bashrc
