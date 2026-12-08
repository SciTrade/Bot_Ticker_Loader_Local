import time
import signal
import sys
import os
from bot_yfinance import Bot_Yfinance_Ticker_Loader

# Variável global para o bot
bot = None

def signal_handler(sig, frame):
    """Handler para capturar Ctrl+C de forma elegante"""
    print('\n🛑 Sinal de interrupção recebido...')
    if bot:
        print('⏳ Parando o bot...')
        bot.stop()
        print('✅ Bot parado com sucesso!')
    sys.exit(0)

def show_status():
    """Mostra o status atual do bot"""
    if bot:
        status = bot.get_status()
        print("\n📊 STATUS DO BOT:")
        print(f"   🔄 Rodando: {'Sim' if status['is_running'] else 'Não'}")
        print(f"   ⏱️  Frequência: {status['frequency_minutes']} minutos")
        print(f"   🕐 Hora início: {status['start_hour']}:00")
        print(f"   💾 Banco: {status['db_path']}")
        print(f"   📝 Log: {status['log_path']}")
        print(f"   📅 Próxima execução: {status['next_execution']}")
        print(f"   📋 Jobs agendados: {status['scheduled_jobs']}")

def main():
    global bot
    
    # Configurar handler para Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    
    print("🤖 BOT YFINANCE TICKER LOADER")
    print("=" * 40)
    
    try:
        # Verificar se os arquivos necessários existem
        if not os.path.exists('yfinance_loader.py'):
            print("❌ Erro: Arquivo 'yfinance_loader.py' não encontrado!")
            return
        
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
        
        # Mostrar status
        show_status()
        
        print("\n💡 COMANDOS:")
        print("   - Pressione Ctrl+C para parar o bot")
        print("   - O bot executará automaticamente a cada 30 minutos")
        print("   - Logs serão salvos em 'yfin_tic_load_log.txt'")
        print("\n🔄 Bot rodando... (aguardando próxima execução)")
        
        # Loop principal - manter o programa rodando
        while True:
            time.sleep(30)  # Aguardar 30 segundos
            
            # Opcional: mostrar status periodicamente
            # show_status()
            
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        if bot:
            bot.stop()

if __name__ == "__main__":
    main()