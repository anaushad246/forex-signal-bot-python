module.exports = {
  apps : [{
    name: "forex-signal-bot-py",
    
    // We run python directly with the module flag to avoid import errors
    script: "./venv/Scripts/python.exe",
    args: "-m uvicorn app:app --host 0.0.0.0 --port 8001",

    // 1. Environment Variables
    env: {
      // CRITICAL: This forces Python logs to appear instantly in PM2
      PYTHONUNBUFFERED: "1", 
      // Ensures your config.py loads the right settings
      ENV: "production"
    },

    // 2. Resilience Settings
    watch: false,             // Don't restart on file changes (safer for trading)
    max_memory_restart: '500M', // Restart if it leaks memory
    restart_delay: 3000,      // Wait 3s before restarting if it crashes
    
    // 3. Log Paths (Same as NSSM text files)
    log_date_format: "YYYY-MM-DD HH:mm:ss",
    error_file: "./logs/pm2-py-err.log",
    out_file: "./logs/pm2-py-out.log",
    merge_logs: true,
  }]
};