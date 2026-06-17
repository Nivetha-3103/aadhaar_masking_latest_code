import axios from "axios";
import { BASE_URL } from "../utils/Config";

export const fetchDashboardDetails = async (
  fromDate,
  toDate,
  filterType = "all"
) => {
  try {
    const response = await axios.get(`${BASE_URL}/dashboard-details`, {
      params: {
        fromDate,
        toDate,
        filterType,
      },
    });
    return response.data;
  } catch (error) {
    console.error("Error fetching dashboard details:", error);
    throw error;
  }
};

export const fetchProcessNames = async () => {
  const response = await axios.get(`${BASE_URL}/process-names`);
  return response.data;
};

export const fetchProcessLiveness = async () => {
  const response = await axios.get(`${BASE_URL}/process-liveness`);
  return response.data;
};

export const fetchCpuUtilization = async () => {
  const response = await axios.get(`${BASE_URL}/cpu-liveness`);
  return response.data.description;
};

export const fetchMemoryUtilization = async () => {
  const response = await axios.get(`${BASE_URL}/memory-liveness`);
  return response.data.description;
};
