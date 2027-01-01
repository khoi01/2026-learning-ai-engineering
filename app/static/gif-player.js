(() => {
  "use strict";

  const SPEEDS = [0.25, 0.5, 0.75, 1, 1.5, 2];
  const STORAGE_KEY = "gif-speed";

  function loadSpeed() {
    const value = Number(localStorage.getItem(STORAGE_KEY));
    return SPEEDS.includes(value) ? value : 1;
  }

  function saveSpeed(speed) {
    localStorage.setItem(STORAGE_KEY, String(speed));
  }

  function frameDelay(info, speed) {
    const hundredths = info.delay > 0 ? info.delay : 10;
    return Math.max(20, (hundredths * 10) / speed);
  }

  function button(label, className) {
    const node = document.createElement("button");
    node.type = "button";
    node.className = className;
    node.textContent = label;
    return node;
  }

  async function enhance(img) {
    const figure = document.createElement("figure");
    figure.className = "gif-player";
    figure.dataset.speed = String(loadSpeed());
    img.replaceWith(figure);
    figure.append(img);

    try {
      const response = await fetch(img.currentSrc || img.src);
      if (!response.ok) throw new Error("GIF download failed");
      const reader = new GifReader(new Uint8Array(await response.arrayBuffer()));
      if (reader.numFrames() < 2) return;

      const canvas = document.createElement("canvas");
      canvas.width = reader.width;
      canvas.height = reader.height;
      canvas.setAttribute("role", "img");
      canvas.setAttribute("aria-label", img.alt || "Lesson animation");
      const context = canvas.getContext("2d");

      const controls = document.createElement("div");
      controls.className = "gif-controls";
      const slower = button("Slower", "btn btn-small");
      const faster = button("Faster", "btn btn-small");
      const pause = button("Pause", "btn btn-small");
      const speedLabel = document.createElement("span");
      speedLabel.className = "gif-speed";
      speedLabel.setAttribute("aria-live", "polite");
      controls.append(slower, speedLabel, faster, pause);

      img.hidden = true;
      figure.append(canvas, controls);

      let speed = loadSpeed();
      let paused = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      let frameNumber = 0;
      let previousFrameInfo = null;
      let previousImageData = null;
      let timer = null;

      const syncControls = () => {
        figure.dataset.speed = String(speed);
        speedLabel.textContent = `${speed}×`;
        slower.disabled = speed === SPEEDS[0];
        faster.disabled = speed === SPEEDS[SPEEDS.length - 1];
        pause.textContent = paused ? "Play" : "Pause";
        pause.setAttribute("aria-pressed", paused ? "true" : "false");
      };

      const draw = () => {
        if (frameNumber === reader.numFrames()) {
          frameNumber = 0;
          previousFrameInfo = null;
          previousImageData = null;
        }

        const frameInfo = reader.frameInfo(frameNumber);
        if (frameNumber === 0) context.clearRect(0, 0, reader.width, reader.height);

        if (previousFrameInfo) {
          if (previousFrameInfo.disposal === 2) {
            context.clearRect(
              previousFrameInfo.x,
              previousFrameInfo.y,
              previousFrameInfo.width,
              previousFrameInfo.height,
            );
          } else if (previousFrameInfo.disposal === 3 && previousImageData) {
            context.putImageData(previousImageData, 0, 0);
          }
        }

        if (frameNumber === 0 || frameInfo.disposal < 2) {
          previousImageData = context.getImageData(0, 0, reader.width, reader.height);
        }

        const imageData = context.getImageData(0, 0, reader.width, reader.height);
        reader.decodeAndBlitFrameRGBA(frameNumber, imageData.data);
        context.putImageData(imageData, 0, 0);
        previousFrameInfo = frameInfo;
        frameNumber += 1;

        if (!paused) timer = setTimeout(draw, frameDelay(frameInfo, speed));
      };

      const restartTimer = () => {
        clearTimeout(timer);
        if (paused) return;
        const shown = reader.frameInfo((frameNumber + reader.numFrames() - 1) % reader.numFrames());
        timer = setTimeout(draw, frameDelay(shown, speed));
      };

      slower.addEventListener("click", () => {
        const index = SPEEDS.indexOf(speed);
        if (index > 0) {
          speed = SPEEDS[index - 1];
          saveSpeed(speed);
          syncControls();
          restartTimer();
        }
      });
      faster.addEventListener("click", () => {
        const index = SPEEDS.indexOf(speed);
        if (index < SPEEDS.length - 1) {
          speed = SPEEDS[index + 1];
          saveSpeed(speed);
          syncControls();
          restartTimer();
        }
      });
      pause.addEventListener("click", () => {
        paused = !paused;
        syncControls();
        if (paused) clearTimeout(timer);
        else draw();
      });

      syncControls();
      draw();
    } catch {
      figure.replaceWith(img);
    }
  }

  document.querySelectorAll('.prose img[src$=".gif"]').forEach((img) => {
    enhance(img);
  });
})();
