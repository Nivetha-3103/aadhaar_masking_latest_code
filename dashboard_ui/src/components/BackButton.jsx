import { useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";

const BackButton = () => {
  const navigate = useNavigate();

  return (
    <button
      onClick={() => navigate("/dashboard")}
      className="flex items-center border border-red-600 text-red-700 hover:text-red-800 hover:border-red-800 font-medium text-xs px-2 py-0.5 rounded hover:cursor-pointer"
    >
      <ArrowLeft className="mr-1" size={14} />
      Back
    </button>
  );
};

export default BackButton;
