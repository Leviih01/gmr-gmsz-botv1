module.exports = {
  apps: [{
    name: 'gmsz-discord-bot',
    script: 'bot.py',
    interpreter: 'venv/bin/python3',
    cwd: __dirname,
    env: {
      NODE_ENV: 'production'
    },
    error_file: './logs/err.log',
    out_file: './logs/out.log',
    log_date_format: 'YYYY-MM-DD HH:mm:ss Z',
    merge_logs: true,
    autorestart: true,
    watch: false,
    max_memory_restart: '1G'
  }]
};

