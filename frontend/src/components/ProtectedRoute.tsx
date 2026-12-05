import { Navigate, Outlet, useLocation } from "react-router-dom";
import { peekLogoutRedirect, useAuth } from "../auth/AuthContext";

/** Layout guard: unauthenticated users are sent to login; children render via Outlet. */
export default function ProtectedRoute() {
  const { isAuthenticated } = useAuth();
  const location = useLocation();

  if (!isAuthenticated) {
    const logoutTo = peekLogoutRedirect();
    if (logoutTo) {
      return <Navigate to={logoutTo} replace />;
    }
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  return <Outlet />;
}
