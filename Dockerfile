# neat-content bot on Agent 37: the Claude Code base image, the Slack listener and its locked-down tools.
# Everything is baked under /opt/neatcontent and owned by root, so a run can read it but never change it.
# The home folder is the machine's disk and is masked at run time: nothing is baked there.
FROM ghcr.io/agent37-platform/claude-code-base:latest

USER root
ENV DEBIAN_FRONTEND=noninteractive

# bubblewrap and socat: Claude Code's sandbox on Linux (every run needs it). python3-venv: the listener.
# chromium-headless-shell, ffmpeg and fonts: for cutting films. The headless shell draws frames about five times faster than chromium.
RUN apt-get update \
 && apt-get install -y --no-install-recommends bubblewrap socat python3-venv ca-certificates \
      chromium chromium-headless-shell ffmpeg fontconfig fonts-inter fonts-noto-color-emoji \
 && rm -rf /var/lib/apt/lists/* \
 && bwrap --version && chromium --version && dpkg -L chromium-headless-shell | grep -E '/chromium-headless-shell$'

# The Claude Code version the sandbox check was last passed on. --prefix: the base image's own npm
# prefix is in the home folder, which the disk covers at run time.
ARG CLAUDE_CODE_VERSION=2.1.358
RUN npm install -g --prefix /usr/local @anthropic-ai/claude-code@${CLAUDE_CODE_VERSION} \
 && /usr/local/bin/claude --version

# The film editor: HyperFrames draws a page frame by frame, GSAP moves things in it. Fixed versions, no network at run time.
ARG HYPERFRAMES_VERSION=0.10.31
ARG GSAP_VERSION=3.15.1
RUN mkdir -p /opt/editor && cd /opt/editor && npm init -y > /dev/null \
 && npm install --no-audit --no-fund --ignore-scripts hyperframes@${HYPERFRAMES_VERSION} gsap@${GSAP_VERSION} \
 && test -f node_modules/gsap/dist/gsap.min.js && node node_modules/hyperframes/bin/hyperframes.mjs --version \
 && chmod -R a+rX,go-w /opt/editor

# The listener's own Python, built on the system one (the image's default python3 lives in the home folder).
COPY requirements.txt /opt/neatcontent/requirements.txt
RUN /usr/bin/python3 -m venv /opt/neatcontent/venv \
 && /opt/neatcontent/venv/bin/pip install --no-cache-dir -r /opt/neatcontent/requirements.txt

# The same layout as the repo, so every path the bot works out from its own location holds here too.
COPY neatcontent /opt/neatcontent/neatcontent
COPY library /opt/neatcontent/library
COPY bin /opt/neatcontent/bin
COPY pack /opt/neatcontent/pack
COPY skill /opt/neatcontent/skill
COPY scripts /opt/neatcontent/scripts
COPY tests /opt/neatcontent/tests
COPY clients /opt/neatcontent/clients
COPY boot /opt/neatcontent/boot
COPY camera /opt/neatcontent/camera
RUN chmod 0755 /opt/neatcontent/bin/* /opt/neatcontent/boot/*.sh \
 && chown -R root:root /opt/neatcontent \
 && chmod -R a+rX,go-w /opt/neatcontent

USER node
