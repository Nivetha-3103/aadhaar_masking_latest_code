import { Link } from "react-router-dom";
import "../styles/NotFound.css";

const AccessDenied = () => {
  return (
    <section className="page_404">
      <div className="container404">
        <div className="row">
          <div className="col-sm-12 text-center">
            <div className="four_zero_four_bg1"></div>

            <div className="contant_box_404">
              <h3 className="h2">Access Denied</h3>
              <p>You do not have permission to view this page.</p>
              <Link to="/" className="link_404">
                Back to Login
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default AccessDenied;
