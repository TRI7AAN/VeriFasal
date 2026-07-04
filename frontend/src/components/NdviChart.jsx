import { useEffect, useRef } from 'react';
import Chart from 'chart.js/auto';

export default function NdviChart({ series, capturedAt }) {
  const chartRef = useRef(null);
  const chartInstance = useRef(null);

  useEffect(() => {
    if (!chartRef.current || !series || !series.length) return;

    if (chartInstance.current) {
      chartInstance.current.destroy();
    }

    const labels = series.map(p => p.date);
    const values = series.map(p => p.ndvi);

    let claimLineIndex = null;
    if (capturedAt) {
      const claimDate = capturedAt.split("T")[0];
      let minDiff = Infinity;
      series.forEach((p, i) => {
        const diff = Math.abs(new Date(p.date) - new Date(claimDate));
        if (diff < minDiff) { 
          minDiff = diff; 
          claimLineIndex = i; 
        }
      });
    }

    const ctx = chartRef.current.getContext('2d');
    const gradient = ctx.createLinearGradient(0, 0, 0, 160);
    gradient.addColorStop(0, "rgba(22,163,74,0.25)");
    gradient.addColorStop(1, "rgba(22,163,74,0.00)");

    const claimDateLinePlugin = {
      id: "claimDateLine",
      afterDraw(chart) {
        if (claimLineIndex === null) return;
        const meta = chart.getDatasetMeta(0);
        if (!meta.data[claimLineIndex]) return;
        const x = meta.data[claimLineIndex].x;
        const { top, bottom } = chart.chartArea;
        const ctx2 = chart.ctx;
        ctx2.save();
        ctx2.beginPath();
        ctx2.setLineDash([5, 4]);
        ctx2.strokeStyle = "#d97706";
        ctx2.lineWidth = 2;
        ctx2.moveTo(x, top);
        ctx2.lineTo(x, bottom);
        ctx2.stroke();
        ctx2.fillStyle = "#d97706";
        ctx2.font = "bold 10px Inter, sans-serif";
        ctx2.fillText("Claim Date", x + 4, top + 12);
        ctx2.restore();
      },
    };

    chartInstance.current = new Chart(ctx, {
      type: "line",
      data: {
        labels,
        datasets: [{
          label: "NDVI",
          data: values,
          borderColor: "#16a34a",
          borderWidth: 2.5,
          pointRadius: 4,
          pointBackgroundColor: "#16a34a",
          pointBorderColor: "#fff",
          pointBorderWidth: 2,
          fill: true,
          backgroundColor: gradient,
          tension: 0.3,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: ctx => `NDVI: ${ctx.parsed.y.toFixed(3)}`,
            },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { font: { size: 11 }, maxRotation: 45 },
          },
          y: {
            min: 0,
            max: 1,
            grid: { color: "rgba(0,0,0,.06)" },
            ticks: { font: { size: 11 }, stepSize: 0.2 },
            title: { display: true, text: "NDVI", font: { size: 11 } },
          },
        },
      },
      plugins: [claimDateLinePlugin],
    });

    return () => {
      if (chartInstance.current) {
        chartInstance.current.destroy();
      }
    };
  }, [series, capturedAt]);

  return <canvas ref={chartRef} />;
}
