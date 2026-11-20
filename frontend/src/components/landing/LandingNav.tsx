import { Moon, Sun } from "lucide-react";
import { Link } from "react-router-dom";

import { useAuth } from "../../app/auth";
import { useTheme } from "../../app/theme";
import { Wordmark } from "../brand/Logo";
import { Button } from "../ui/Button";
import styles from "./LandingNav.module.css";

export function LandingNav() {
  const { status } = useAuth();
  const { resolved, setPreference } = useTheme();

  return (
    <header className={styles.nav}>
      <div className={styles.inner}>
        <Link to="/" aria-label="MNEMOS home" style={{ textDecoration: "none" }}>
          <Wordmark />
        </Link>
        <nav className={styles.links} aria-label="Landing">
          <a className={styles.link} href="#product">
            Product
          </a>
          <a className={styles.link} href="#agents">
            Agents
          </a>
          <a className={styles.link} href="#evidence">
            Evidence
          </a>
          <a className={styles.link} href="#memory">
            Memory
          </a>
        </nav>
        <div className={styles.actions}>
          <button
            type="button"
            className={styles.themeToggle}
            aria-label={resolved === "dark" ? "Switch to light theme" : "Switch to dark theme"}
            onClick={() => setPreference(resolved === "dark" ? "light" : "dark")}
          >
            {resolved === "dark" ? <Sun size={18} /> : <Moon size={18} />}
          </button>
          {status === "signed_in" ? (
            <Link to="/app" style={{ textDecoration: "none" }}>
              <Button>Open workspace</Button>
            </Link>
          ) : (
            <>
              <Link to="/signin" style={{ textDecoration: "none" }}>
                <Button variant="ghost">Sign in</Button>
              </Link>
              <Link to="/signin" style={{ textDecoration: "none" }}>
                <Button>Get started</Button>
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
