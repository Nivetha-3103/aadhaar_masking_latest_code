import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";
import Layout from "../layouts/Layout";
import Login from "../pages/Login";
import Dashboard from "../pages/Dashboard";
import Documents from "../pages/Documents";
import MonthWise from "../pages/MonthWise";
import HealthCheckup from "../pages/HealthCheckup";
import NotFound from "../pages/NotFound";
import AccessDenied from "../pages/AccessDenied";
import PrivateRoute from "./PrivateRoute";

const privateRoutes = [
  { path: "/app", title: "Dashboard Overview", element: <Dashboard /> },
  { path: "/dashboard", title: "Dashboard Overview", element: <Dashboard /> },
  { path: "/documents", title: "Document Details", element: <Documents /> },
  { path: "/monthwise", title: "Month wise Details", element: <MonthWise /> },
  { path: "/settings", title: "Health Checkup", element: <HealthCheckup /> },
];

function AppRouter() {
  const isAuthenticated = localStorage.getItem("isAuthenticated") === "true";

  return (
    <Router>
      <Routes>
        <Route
          path="/"
          element={isAuthenticated ? <Navigate to="/dashboard" /> : <Login />}
        />
        <Route path="/login" element={<Login />} />

        {privateRoutes.map(({ path, title, element }) => (
          <Route
            key={path}
            path={path}
            element={
              <PrivateRoute>
                <Layout
                  title={
                    <>
                      <span className="text-red-700">ABHI | </span>
                      <span>{title}</span>
                    </>
                  }
                >
                  {element}
                </Layout>
              </PrivateRoute>
            }
          />
        ))}

        <Route path="/404" element={<NotFound />} />
        <Route path="/unauthorized" element={<AccessDenied />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Router>
  );
}

export default AppRouter;
