import { Doughnut } from "react-chartjs-2";
import { Chart, ArcElement, Tooltip, Legend } from "chart.js";
Chart.register(ArcElement, Tooltip, Legend);

const DonutChart = ({ avgTimes }) => {
  const labels = [
    "Avg Processing Time",
    "Avg Extraction Time",
    "Avg Identification Time",
    "Avg Masking Time",
    "Avg Output Generation Time",
  ];

  const data = {
    labels,
    datasets: [
      {
        data: [
          avgTimes.processing.toFixed(2),
          avgTimes.extraction.toFixed(2),
          avgTimes.identification.toFixed(2),
          avgTimes.masking.toFixed(2),
          avgTimes.output.toFixed(2),
        ],
        backgroundColor: [
          "#ef4444", // red
          "#3b82f6", // blue
          "#10b981", // green
          "#f59e0b", // yellow
          "#6366f1", // indigo
        ],
        borderWidth: 0,
      },
    ],
  };

  const total = Object.values(avgTimes).reduce((a, b) => a + b, 0);

  const options = {
    cutout: "60%",
    plugins: {
      tooltip: {
        callbacks: {
          label: function (context) {
            return `${context.label}: ${context.formattedValue} sec`;
          },
        },
      },
      legend: {
        display: false,
        position: "bottom",
        labels: {
          boxWidth: 14,
          font: { size: 12 },
          padding: 12, // add space
          usePointStyle: true,
        },
        maxWidth: 300, // force wrap
      },
    },
  };

  return (
    <div className="relative w-44 h-44">
      {" "}
      {/* slightly bigger */}
      <Doughnut data={data} options={options} />
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="text-xs font-semibold text-gray-700">
          {total.toFixed(2)} sec
        </span>
      </div>
    </div>
  );
};

export default DonutChart;
