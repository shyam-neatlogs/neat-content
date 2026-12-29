# neat-content bot: Agent37 Claude Code base + Facet (Linux CLI) + Slack Socket Mode listener.
# Everything is baked under /opt (the home folder /home/node is masked at runtime).
FROM ghcr.io/agent37-platform/claude-code-base:latest

USER root
ENV DEBIAN_FRONTEND=noninteractive

# Fonts: Inter from Debian; Instrument Sans and Geist Mono (the Neatlogs identity) from google/fonts.
RUN apt-get update \
 && apt-get install -y --no-install-recommends fonts-inter fonts-dejavu-core fonts-noto-color-emoji fontconfig curl ca-certificates chromium git gh openssh-client \
 && mkdir -p /usr/local/share/fonts/neatcontent \
 && curl -fsSL -o "/usr/local/share/fonts/neatcontent/InstrumentSans.ttf" \
      "https://raw.githubusercontent.com/google/fonts/main/ofl/instrumentsans/InstrumentSans%5Bwdth%2Cwght%5D.ttf" \
 && curl -fsSL -o "/usr/local/share/fonts/neatcontent/InstrumentSans-Italic.ttf" \
      "https://raw.githubusercontent.com/google/fonts/main/ofl/instrumentsans/InstrumentSans-Italic%5Bwdth%2Cwght%5D.ttf" \
 && curl -fsSL -o "/usr/local/share/fonts/neatcontent/GeistMono.ttf" \
      "https://raw.githubusercontent.com/google/fonts/main/ofl/geistmono/GeistMono%5Bwght%5D.ttf" \
 && fc-cache -f \
 && rm -rf /var/lib/apt/lists/*

# agent-browser drives the kept headless Chromium (boot/browser.sh) over CDP.
# --prefix /usr/local: the base image's npm prefix is under /home/node, which the disk covers at runtime.
RUN npm install -g --prefix /usr/local agent-browser@0.45.0 && /usr/local/bin/agent-browser --version && chromium --version
ENV AGENT_BROWSER_EXECUTABLE_PATH=/usr/bin/chromium

# Facet: the Linux CLI built from Facet main on the owner's Mac (build/facet), and its skill.
COPY vendor/facet /usr/local/bin/facet
RUN chmod 0755 /usr/local/bin/facet && /usr/local/bin/facet --version

# Listener.
COPY requirements.txt /opt/neatcontent/requirements.txt
RUN python3 -m venv /opt/neatcontent/venv \
 && /opt/neatcontent/venv/bin/pip install --no-cache-dir -r /opt/neatcontent/requirements.txt
COPY neatcontent /opt/neatcontent/neatcontent
COPY library/designs.py /usr/local/bin/designs
COPY library/step.py /usr/local/bin/step
COPY library/dev_signin.py /usr/local/bin/dev-signin
COPY library/qat_up.py /usr/local/bin/qat-up
COPY library/app_code.py /usr/local/bin/app-code
COPY library/require_step.py /opt/neatcontent/require_step.py
COPY boot/claude-settings.json /opt/neatcontent/claude-settings.json
COPY boot /opt/neatcontent/boot
COPY skill /opt/neatcontent/skill
COPY skills /opt/neatcontent/skills
RUN chmod 0755 /opt/neatcontent/boot/*.sh /usr/local/bin/designs /usr/local/bin/step /usr/local/bin/dev-signin /usr/local/bin/qat-up /usr/local/bin/app-code && chmod -R a+rX /opt/neatcontent \
 && chmod 0755 /opt/neatcontent/skills/facet-kit/scripts/fk /opt/neatcontent/skills/neat-soft/scripts/*.sh \
 && ln -sf /opt/neatcontent/skills/facet-kit/scripts/fk /usr/local/bin/fk

USER node
