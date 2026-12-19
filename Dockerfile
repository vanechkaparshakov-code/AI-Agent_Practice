FROM python:3.11-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash ca-certificates git wget \
    && wget -q -O /tmp/microsoft.deb https://packages.microsoft.com/config/debian/12/packages-microsoft-prod.deb \
    && dpkg -i /tmp/microsoft.deb \
    && apt-get update \
    && apt-get install -y --no-install-recommends powershell \
    && rm -rf /var/lib/apt/lists/* /tmp/microsoft.deb

RUN useradd --uid 1000 --create-home sandbox
ENV POWERSHELL_TELEMETRY_OPTOUT=1
USER 1000:1000
WORKDIR /workspace
