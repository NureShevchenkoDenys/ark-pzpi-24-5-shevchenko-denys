// Побудова графіка температури та потужності обдуву на полотні Canvas.
const PADDING = { left: 50, right: 45, top: 25, bottom: 30 };
const COLORS = { temperature: "#b3261e", duty: "#14466b", grid: "#d5dae0", text: "#333" };
const GRID_LINES = 5;

export function drawChart(canvas, points, labels) {
  const context = canvas.getContext("2d");
  context.clearRect(0, 0, canvas.width, canvas.height);
  if (points.length < 2) return;

  const width = canvas.width - PADDING.left - PADDING.right;
  const height = canvas.height - PADDING.top - PADDING.bottom;
  const lastMoment = points.at(-1).elapsed_seconds;
  const temperatures = points.map((point) => point.temperature);
  const low = Math.floor(Math.min(...temperatures) - 1);
  const high = Math.ceil(Math.max(...temperatures) + 1);

  const toX = (seconds) => PADDING.left + (seconds / lastMoment) * width;
  const toY = (share) => PADDING.top + (1 - share) * height;

  drawGrid(context, { canvas, toX, toY, low, high, lastMoment });
  drawLine(context, points, COLORS.temperature,
    (point) => [toX(point.elapsed_seconds), toY((point.temperature - low) / (high - low))]);
  drawLine(context, points, COLORS.duty,
    (point) => [toX(point.elapsed_seconds), toY(point.duty / 100)]);

  context.textAlign = "left";
  context.fillStyle = COLORS.temperature;
  context.fillText(labels.temperature, PADDING.left, 14);
  context.fillStyle = COLORS.duty;
  context.fillText(labels.duty, PADDING.left + 200, 14);
}

function drawGrid(context, { canvas, toX, toY, low, high, lastMoment }) {
  context.font = "12px sans-serif";
  context.lineWidth = 1;
  for (let index = 0; index <= GRID_LINES; index += 1) {
    const share = index / GRID_LINES;
    const y = toY(share);
    context.strokeStyle = COLORS.grid;
    context.beginPath();
    context.moveTo(PADDING.left, y);
    context.lineTo(canvas.width - PADDING.right, y);
    context.stroke();
    context.fillStyle = COLORS.text;
    context.textAlign = "right";
    context.fillText((low + share * (high - low)).toFixed(1), PADDING.left - 6, y + 4);
    context.textAlign = "left";
    context.fillText(String(share * 100), canvas.width - PADDING.right + 6, y + 4);
    context.textAlign = "center";
    context.fillText(Math.round(share * lastMoment), toX(share * lastMoment), canvas.height - 8);
  }
}

function drawLine(context, points, color, project) {
  context.strokeStyle = color;
  context.lineWidth = 2;
  context.beginPath();
  points.forEach((point, index) => {
    const [x, y] = project(point);
    if (index === 0) context.moveTo(x, y);
    else context.lineTo(x, y);
  });
  context.stroke();
}
