# n8n 1.100.0 + docker CLI. Windows host'ta /usr/bin/docker bind-mount'u
# bir klasor olusturup CLI'yi kiriyordu; CLI imaja gomulur, yalnizca sock baglanir.
# /usr/bin/docker bir sarmalayicidir. Bayraklar kapaliyken docker.real ile ayni isi yapar.
# +B acikken restart/stop/kill oncesi snapshot alir; rm/prune uygulanmaz.
# Faz 3: safeheal-guard.js yazma girisimlerini audit'e yazar; guardrail acikken aksiyon sinirini
# ve ikinci onayi uygular (karar n8n akisindan bagimsiz).
FROM n8nio/n8n:1.100.0
USER root
RUN apk add --no-cache docker-cli wget \
    && mv /usr/bin/docker /usr/bin/docker.real
COPY docker-wrap.sh /usr/bin/docker
COPY safeheal-presnap.sh /usr/local/bin/safeheal-presnap.sh
COPY safeheal-guard.js /usr/local/bin/safeheal-guard.js
RUN chmod 755 /usr/bin/docker /usr/local/bin/safeheal-presnap.sh /usr/local/bin/safeheal-guard.js
