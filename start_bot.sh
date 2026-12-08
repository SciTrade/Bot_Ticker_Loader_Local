#!/bin/bash
# Script para iniciar o Bot Ticker Loader Local no ambiente base do Anaconda

# Define o diretório de trabalho
cd /home/data-admin/Projects/Trading_System/Bot_Ticker_Loader_Local

# Executa o Python do ambiente base do Anaconda
/home/data-admin/anaconda3/bin/python3.13 main.py >> /home/data-admin/Projects/Trading_System/Bot_Ticker_Loader_Local/log.txt 2>&1



