# Lean 4 with a prebuilt Mathlib, so a check needs no network and no files from the host.
FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl git zstd \
    && rm -rf /var/lib/apt/lists/*
ENV ELAN_HOME=/opt/elan PATH=/opt/elan/bin:$PATH
RUN curl -sSf https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh \
    | sh -s -- -y --no-modify-path --default-toolchain none
COPY project /project
WORKDIR /project
# Fetch the built Mathlib, then keep only what `lean` needs to import it.
RUN lake exe cache get \
    && rm -rf /root/.cache /project/.lake/packages/*/.git \
    && printf '#!/bin/sh\nexport LEAN_PATH=%s\nexec %s --stdin -DmaxHeartbeats=400000\n' \
       "$(ls -d /project/.lake/packages/*/.lake/build/lib/lean | paste -sd: -)" "$(elan which lean)" \
       > /usr/local/bin/check-lean \
    && chmod 755 /usr/local/bin/check-lean && chmod -R a+rX /opt/elan /project
ENTRYPOINT ["/usr/local/bin/check-lean"]
