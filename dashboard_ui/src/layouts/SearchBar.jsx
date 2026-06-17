import { useState, useEffect } from "react";
import { ArrowRight } from "lucide-react";
import { useNavigate } from "react-router-dom";

const searchData = [
  { labels: ["Dashboard", "Overview", "Home"], path: "/dashboard" },
  { labels: ["Documents", "Files", "Document Details"], path: "/documents" },
  { labels: ["Month", "Month wise", "Report"], path: "/monthwise" },
  {
    labels: [
      "Health",
      "Checkup",
      "Health Checkup",
      "Settings",
      "Memory",
      "Storage",
    ],
    path: "/settings",
  },
];

function SearchBar() {
  const [query, setQuery] = useState("");
  const [typedPlaceholder, setTypedPlaceholder] = useState("");
  const [index, setIndex] = useState(0);
  const [suggestions, setSuggestions] = useState([]);
  const navigate = useNavigate();

  const placeholderText = "Type here to search...";

  useEffect(() => {
    const typingSpeed = 100;
    const resetDelay = 30000;
    if (index < placeholderText.length) {
      const timeout = setTimeout(() => {
        setTypedPlaceholder(placeholderText.slice(0, index + 1));
        setIndex((prev) => prev + 1);
      }, typingSpeed);
      return () => clearTimeout(timeout);
    } else {
      const timeout = setTimeout(() => {
        setTypedPlaceholder("");
        setIndex(0);
      }, resetDelay);
      return () => clearTimeout(timeout);
    }
  }, [index]);

  const handleSearch = (searchQuery) => {
    const finalQuery = (searchQuery || query).trim().toLowerCase();
    if (!finalQuery) return;

    const match = searchData.find((item) =>
      item.labels.some((label) => label.toLowerCase() === finalQuery)
    );

    if (match) {
      navigate(match.path);
    }

    setQuery("");
    setSuggestions([]);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && suggestions.length) {
      handleSearch(suggestions[0].label); // navigate to first suggestion
    } else if (e.key === "Enter") {
      handleSearch();
    }
  };

  const handleChange = (e) => {
    const value = e.target.value;
    setQuery(value);

    if (value.trim()) {
      const lowerValue = value.trim().toLowerCase();

      const matches = [];
      searchData.forEach((item) => {
        item.labels.forEach((label) => {
          if (label.toLowerCase().includes(lowerValue)) {
            matches.push({ label, path: item.path });
          }
        });
      });

      setSuggestions(matches);
    } else {
      setSuggestions([]);
    }
  };

  return (
    <div className="hidden md:block w-full max-w-md">
      <div className="relative flex flex-col">
        <div className="relative flex items-center">
          <input
            type="text"
            value={query}
            onChange={handleChange}
            onKeyDown={handleKeyDown}
            placeholder={typedPlaceholder}
            className="w-full text-center pl-4 pr-12 py-1 border border-gray-300 rounded-full focus:outline-none focus:ring-1 focus:ring-red-700 focus:border-red-700 placeholder-opacity-100 transition-opacity duration-300 ease-in-out"
          />
          <ArrowRight
            onClick={() => handleSearch()}
            className="absolute rounded-full bg-gray-100 right-3 text-gray-300 p-1 cursor-pointer transition-transform duration-300 hover:scale-110"
            size={24}
          />
        </div>

        {suggestions.length > 0 && (
          <div className="absolute top-full mt-1 w-full bg-white border border-gray-200 rounded-md shadow-lg z-10 max-h-48 overflow-auto">
            {suggestions.map((item, idx) => (
              <div
                key={idx}
                onClick={() => {
                  navigate(item.path);
                  setQuery("");
                  setSuggestions([]);
                }}
                className="px-4 py-2 cursor-pointer hover:bg-gray-100 text-left text-sm"
              >
                {item.label}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default SearchBar;
