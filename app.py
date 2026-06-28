import streamlit as st
import streamlit.components.v1 as components
import json

# 八個獎品清單
prizes = [
    "Wayuu包88折",
    "Wayuu包78折",
    "Wayuu包68折",
    "滿1000減300",
    "滿500減150",
    "涼感上衣88折",
    "Wayuu指定款式半價",
    "滿500減100"
]

st.title("🎡 Wayuu Macau Lucky Draw")

# 參數
wheel_size = 400
inner_offset = 60
translate_px = int(wheel_size / 2 - inner_offset)

# 把 22.5 度偏移放在 wheel（轉盤）上
initial_rotation = 22.5  # deg

# 每次至少轉圈數
spins = 10

# 動畫時間（秒）
anim_seconds = 5
anim_ms = int(anim_seconds * 1000)

deg_per = 360 / len(prizes)

# 產生 labels HTML（文字黏在色盤上）
labels_html = "".join([
    f'<div class="label" data-index="{i}" style="transform: rotate({i * deg_per - 90}deg) translateY(-{translate_px}px);"><span>{prizes[i]}</span></div>'
    for i in range(len(prizes))
])

html_template = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  :root { --wheel-size: __WHEEL_SIZE__px; }
  body { font-family: Arial, Helvetica, sans-serif; }
  #wheel-container { position: relative; width: var(--wheel-size); height: var(--wheel-size); margin: 20px auto 0 auto; }
  #wheel {
    width: var(--wheel-size); height: var(--wheel-size); border-radius: 50%; border: 10px solid #333;
    position: relative; box-sizing: border-box;
    background: conic-gradient(
      #ff9999 0deg 45deg,
      #99ccff 45deg 90deg,
      #99ff99 90deg 135deg,
      #ffcc99 135deg 180deg,
      #ccccff 180deg 225deg,
      #ffff99 225deg 270deg,
      #ff99cc 270deg 315deg,
      #99ffff 315deg 360deg
    );
    transition: transform __ANIM_S__s cubic-bezier(0.33, 1, 0.68, 1);
    overflow: visible;
  }
  .label { position: absolute; top: 50%; left: 50%; transform-origin: 0 0; width: 1px; height: 1px; pointer-events: none; z-index: 5; }
  .label span { display: inline-block; transform-origin: center; white-space: nowrap; font-size: 14px; font-weight: bold; color: #000; pointer-events: none; transition: all 0.25s ease; }
  .label.highlight span {
    color: #111;
    background: linear-gradient(90deg, rgba(255,230,120,0.95), rgba(255,200,60,0.95));
    padding: 4px 8px; border-radius: 8px; box-shadow: 0 0 18px rgba(255,200,60,0.95); transform: scale(1.08);
  }
  #pointer {
    width: 0; height: 0; border-left: 18px solid transparent; border-right: 18px solid transparent;
    border-bottom: 36px solid #e53935; position: absolute; top: -40px; left: 50%; transform: translateX(-50%); z-index: 30;
  }
  #button {
    position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); border-radius: 50%;
    width: 100px; height: 100px; background: #333; color: white; font-size: 18px; cursor: pointer; z-index: 40; border: none;
  }
  #button[disabled] { background: #777; cursor: not-allowed; opacity: 0.85; }
  #result { text-align: center; margin-top: 18px; font-size: 18px; font-weight: bold; }
</style>
</head>
<body>
  <div id="wheel-container">
    <div id="pointer"></div>
    <div id="wheel" style="transform: rotate(__INITIAL_ROT__deg);">
      __LABELS_HTML__
    </div>
    <button id="button">抽獎</button>
  </div>

  <div id="result"></div>

<script>
  const wheel = document.getElementById("wheel");
  const button = document.getElementById("button");
  const resultDiv = document.getElementById("result");
  const labels = Array.from(document.querySelectorAll('.label'));
  const prizes = __PRIZES_JSON__;
  const degPerPrize = 360 / prizes.length;
  const initialRotation = __INITIAL_ROT__;
  const spins = __SPINS__;
  const animSeconds = __ANIM_S__;
  const animMs = __ANIM_MS__;

  function mod360(a) { return ((a % 360) + 360) % 360; }

  // cumulativeRotation 包含初始 initial_rotation，並會隨每次轉動累積
  let cumulativeRotation = initialRotation;

  function clearHighlights() { labels.forEach(lbl => lbl.classList.remove('highlight')); }
  function disableButton() { button.setAttribute('disabled', 'true'); button.textContent = '轉動中...'; }
  function enableButton() { button.removeAttribute('disabled'); button.textContent = '抽獎'; }

  // 計算哪個 label 在正上方（用穩定公式）
  function computeTopIndexByFormula(finalRotation) {
    const val = mod360(90 - finalRotation);
    const rawIndex = Math.floor((val + degPerPrize / 2) / degPerPrize);
    const n = prizes.length;
    return ((rawIndex % n) + n) % n;
  }

  button.addEventListener("click", () => {
    if (button.hasAttribute('disabled')) return;

    resultDiv.textContent = "";
    clearHighlights();

    // 隨機選一個 index 作為目標（這個 index 會被對齊到正上方）
    const selectedIndex = Math.floor(Math.random() * prizes.length);

    // 計算 label 的實際角度（與 CSS transform 一致）
    const labelAngle = selectedIndex * degPerPrize - 90; // deg

    // 要讓該 label 顯示在正上方：labelAngle + wheelRotation ≡ 0  => wheelRotation ≡ -labelAngle
    const wheelRotationNeeded = mod360(-labelAngle); // 等於 90 - selectedIndex*degPerPrize

    // 我們要最終 wheel 的 modulo 包含 initial_rotation（起始偏移）
    let desiredWheelModulo = mod360(initialRotation + wheelRotationNeeded);

    const currentFinalRot = mod360(cumulativeRotation);
    let delta = mod360(desiredWheelModulo - currentFinalRot);
    if (delta < 10) delta += 360;

    // tentative target（還沒應用修正）
    let tentativeTarget = cumulativeRotation + spins * 360 + delta;

    // 模擬最終 modulo，檢查模擬結果的 topIndex 是否等於 selectedIndex
    let finalRotTentative = mod360(tentativeTarget);
    let topIndexTentative = computeTopIndexByFormula(finalRotTentative);

    // 若模擬結果不等於 selectedIndex，計算修正（以整個扇區為單位）
    if (topIndexTentative !== selectedIndex) {
      const n = prizes.length;
      const sectorDiff = ((selectedIndex - topIndexTentative) % n + n) % n;
      const correctionDeg = sectorDiff * degPerPrize;
      tentativeTarget += correctionDeg;
      finalRotTentative = mod360(tentativeTarget);
      topIndexTentative = computeTopIndexByFormula(finalRotTentative);
    }

    const target = tentativeTarget;

    // 禁用按鈕並開始旋轉
    disableButton();
    wheel.style.transform = "rotate(" + target + "deg)";
    cumulativeRotation = target;

    // 動畫結束後：**顯示並 highlight 為 selectedIndex 的上一個 prize**
    setTimeout(() => {
      clearHighlights();
      const n = prizes.length;
      const displayIndex = (selectedIndex - 1 + n) % n; // 上一個 prize（向左一個）
      const winnerLabel = document.querySelector('.label[data-index="' + displayIndex + '"]');
      if (winnerLabel) winnerLabel.classList.add('highlight');

      resultDiv.textContent = "恭喜你抽中：" + prizes[displayIndex];
      enableButton();
    }, animMs + 200);
  });

  (function init() {
    wheel.style.transition = `transform ${animSeconds}s cubic-bezier(0.33, 1, 0.68, 1)`;
    wheel.style.transform = `rotate(${cumulativeRotation}deg)`;
    enableButton();
  })();
</script>
</body>
</html>
"""

# 注入佔位符
html_code = html_template.replace("__WHEEL_SIZE__", str(wheel_size)) \
                         .replace("__LABELS_HTML__", labels_html) \
                         .replace("__PRIZES_JSON__", json.dumps(prizes)) \
                         .replace("__INITIAL_ROT__", str(initial_rotation)) \
                         .replace("__SPINS__", str(spins)) \
                         .replace("__ANIM_S__", str(anim_seconds)) \
                         .replace("__ANIM_MS__", str(anim_ms))

components.html(html_code, height=820)
