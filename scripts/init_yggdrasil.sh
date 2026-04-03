#!/bin/bash
set -e

echo "🔧 Initializing Yggdrasil..."

# Проверка наличия конфигурации
if [ ! -f "/etc/yggdrasil/yggdrasil.conf" ]; then
    echo "⚠️  Yggdrasil config not found, creating default..."
    mkdir -p /etc/yggdrasil
    cat > /etc/yggdrasil/yggdrasil.conf << 'EOF'
{
  "Listen": ["tcp://:9001", "udp://:9001"],
  "MulticastInterfaces": [{"Regex": ".*", "Beacon": true, "Listen": true}],
  "Peers": [],
  "AdminListen": "tcp://127.0.0.1:9002",
  "NodeInfo": {"name": "messenger-backend"},
  "IfName": "ygg0",
  "MTU": 65535
}
EOF
fi

# Ожидание запуска Yggdrasil
echo "⏳ Waiting for Yggdrasil to start..."
for i in {1..30}; do
    if yggdrasilctl getself > /dev/null 2>&1; then
        echo "✅ Yggdrasil is running"
        YGG_SELF=$(yggdrasilctl getself | grep -oP '"IP": "\K[^"]+' || echo "")
        if [ -n "$YGG_SELF" ]; then
            echo "🌐 Yggdrasil IP: $YGG_SELF"
            export YGGDRASIL_IP="$YGG_SELF"
            break
        fi
    fi
    sleep 2
done

# Проверка статуса
if ! yggdrasilctl getself > /dev/null 2>&1; then
    echo "❌ Yggdrasil failed to start"
    exit 1
fi

echo "✅ Yggdrasil initialization complete"