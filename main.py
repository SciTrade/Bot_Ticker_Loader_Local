import time
import signal
import sys
import os
from bot_yfinance import Bot_Yfinance_Ticker_Loader

# Variável global para o bot
bot = None

def signal_handler(sig, frame):
    """Handler para capturar sinais de parada"""
    print('\n🛑 Sinal de parada recebido...')
    if bot:
        print('⏳ Parando o bot...')
        bot.stop()
        print('✅ Bot parado com sucesso!')
    sys.exit(0)

def main():
    global bot
    
    # Configurar handlers para sinais
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("🤖 BOT YFINANCE TICKER LOADER - MODO PRODUÇÃO")
    print("=" * 50)
    
    try:
        # Verificar ambiente
        env = os.getenv('RAILWAY_ENVIRONMENT', 'local')
        print(f"🌍 Ambiente: {env}")
        
        # Criar o bot
        print("🔧 Configurando o bot...")
        bot = Bot_Yfinance_Ticker_Loader(
            frequency_minutes=30,
            start_hour=0,
            db_path='sqtitulos.db'
        )
        
        # Iniciar o bot
        print("🚀 Iniciando o bot...")
        bot.start()
        
        print("✅ Bot iniciado com sucesso!")
        print("🔄 Executando a cada 30 minutos...")
        print("📝 Logs sendo salvos em 'yfin_tic_load_log.txt'")
        
        # Loop principal - manter rodando indefinidamente
        while True:
            time.sleep(60)  # Verificar a cada minuto
            
    except Exception as e:
        print(f"❌ Erro crítico: {e}")
        if bot:
            bot.stop()
        sys.exit(1)

if __name__ == "__main__":
    main()