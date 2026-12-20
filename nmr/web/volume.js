import { setMasterVolume } from "./tune.js";

const level = document.querySelector("#volume-level");
const value = document.querySelector("#volume-value");

function updateVolume() {
  const decibels = Number(level.value);
  const setting = 106 + decibels;
  setMasterVolume(setting);
  const amount = decibels < 0 ? `−${-decibels}` : decibels > 0 ? `+${decibels}` : "0";
  value.textContent = setting === 0 ? "−∞ dB" : `${amount} dB`;
  level.setAttribute("aria-valuetext", setting === 0 ? "Muted" : value.textContent);
}
level.addEventListener("input", updateVolume);
updateVolume();
