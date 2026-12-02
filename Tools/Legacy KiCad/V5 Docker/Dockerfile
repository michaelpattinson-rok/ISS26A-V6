FROM debian:forky-slim@sha256:d337dc50fa1d5493005d8356c64244e64ec221f72204033e93a62845f2358b05

ARG KICAD_VERSION=10.0.8+dfsg-1
ARG LIBRARY_VERSION=10.0.8-1
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       "kicad=${KICAD_VERSION}" \
       "kicad-footprints=${LIBRARY_VERSION}" \
       "kicad-symbols=${LIBRARY_VERSION}" \
       "kicad-packages3d=${LIBRARY_VERSION}" \
       python3 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && kicad-cli version \
    && python3 -c 'import pcbnew; print(pcbnew.GetBuildVersion())'

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3-click python3-rtree ca-certificates \
    && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:6dfb7d6be49f081654fcc271161458aaeadbe19f9db23e57042eb3032570326b https://files.pythonhosted.org/packages/95/85/83ce854a4a96c80835fd35f0d685c58b810df805b39342e13dd615628598/gerbonara-1.5.0-py3-none-any.whl /opt/gerbonara.whl
RUN python3 -m zipfile -e /opt/gerbonara.whl /opt/verification-python \
    && PYTHONPATH=/opt/verification-python python3 -c 'from gerbonara import LayerStack'

ENV PYTHONPATH=/opt/verification-python
ENV HOME=/tmp/verification-home PYTHONDONTWRITEBYTECODE=1 LANG=C.UTF-8
WORKDIR /tmp
ENTRYPOINT ["python3", "/tool/verify.py"]
