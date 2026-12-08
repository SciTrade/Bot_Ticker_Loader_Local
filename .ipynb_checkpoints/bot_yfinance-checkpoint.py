import schedule
import time
import logging
from datetime import datetime, timedelta
import threading
import os
from pathlib import Path

# Importar a classe Yfinance_Ticker_Loader
from yfinance_loader import Yfinance_Ticker_Loader

class Bot_Yfinance_Ticker_Loader:
    def __init__(self, frequency_minutes=30, start_hour=0, db_path='sqtitulos.db'):
        """
        Inicializa o bot para execução automática
        
        Args:
            frequency_minutes: Frequência de execução em minutos (padrão: 30)
            start_hour: Hora de início das execuções (padrão: 0 - meia-noite)
            db_path: Caminho para o banco de dados
        """
        # Criar instância da classe Yfinance_Ticker_Loader
        self.yfinance_loader = Yfinance_Ticker_Loader()
        
        self.frequency_minutes = frequency_minutes
        self.start_hour = start_hour
        self.db_path = db_path
        
        # O log ficará no mesmo diretório do BD
        db_dir = Path(self.db_path).parent
        self.log_path = db_dir / 'yfin_tic_load_log.txt'
        
        self.is_running = False
        
        # Configurar logging
        self._setup_logging()
        
    def _setup_logging(self):
        """Configura o sistema de logging"""
        # Garantir que o diretório existe
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Limpar handlers existentes para evitar duplicação
        for handler in logging.root.handlers[:]:
            logging.root.removeHandler(handler)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_path, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def _execute_process(self):
        """Executa o processo principal com tratamento de erros"""
        try:
            self.logger.info("=" * 50)
            self.logger.info("Iniciando execução do processo de carregamento de tickers")
            
            # Executar a função da classe Yfinance_Ticker_Loader
            self.yfinance_loader.execute_complete_process(
                db_path=self.db_path, 
                import_to_db=True
            )
            
            self.logger.info("Processo de carregamento concluído com sucesso")
            self.logger.info("=" * 50)
            
        except Exception as e:
            self.logger.error(f"Erro durante a execução do processo: {str(e)}")
            self.logger.error("=" * 50)
            
    def _calculate_execution_times(self):
        """Calcula os horários de execução baseados na frequência"""
        execution_times = []
        current_time = self.start_hour * 60  # Converter para minutos
        
        while current_time < 24 * 60:  # 24 horas em minutos
            hours = current_time // 60
            minutes = current_time % 60
            execution_times.append(f"{hours:02d}:{minutes:02d}")
            current_time += self.frequency_minutes
            
        return execution_times
        
    def _schedule_jobs(self):
        """Agenda as execuções baseadas na frequência"""
        execution_times = self._calculate_execution_times()
        
        self.logger.info("Horários agendados:")
        for exec_time in execution_times:
            schedule.every().day.at(exec_time).do(self._execute_process)
            self.logger.info(f"  - {exec_time}")
            
    def start(self):
        """Inicia o bot"""
        if self.is_running:
            self.logger.warning("Bot já está em execução")
            return
            
        self.is_running = True
        self.logger.info("🤖 INICIANDO BOT YFINANCE TICKER LOADER 🤖")
        self.logger.info(f"Frequência: {self.frequency_minutes} minutos")
        self.logger.info(f"Hora de início: {self.start_hour}:00")
        self.logger.info(f"Banco de dados: {self.db_path}")
        self.logger.info(f"Arquivo de log: {self.log_path}")
        
        # Agendar as execuções
        self._schedule_jobs()
        
        # Executar imediatamente na primeira vez
        self.logger.info("Executando processo inicial...")
        self._execute_process()
        
        # Iniciar thread para o scheduler
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
        
        self.logger.info("Bot iniciado com sucesso! ✅")
        
    def _run_scheduler(self):
        """Executa o scheduler em loop"""
        while self.is_running:
            schedule.run_pending()
            time.sleep(60)  # Verificar a cada minuto
            
    def stop(self):
        """Para a execução do bot"""
        self.is_running = False
        schedule.clear()
        self.logger.info("🛑 Bot Yfinance Ticker Loader parado")
        
    def get_status(self):
        """Retorna o status atual do bot"""
        next_exec = self.get_next_execution()
        return {
            'is_running': self.is_running,
            'frequency_minutes': self.frequency_minutes,
            'start_hour': self.start_hour,
            'db_path': self.db_path,
            'log_path': str(self.log_path),
            'next_execution': next_exec.strftime('%Y-%m-%d %H:%M:%S') if next_exec else None,
            'scheduled_jobs': len(schedule.get_jobs())
        }
        
    def get_next_execution(self):
        """Retorna o próximo horário de execução"""
        jobs = schedule.get_jobs()
        if jobs:
            next_run = min(job.next_run for job in jobs)
            return next_run
        return None
