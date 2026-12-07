
import { useState } from "react";
import { BrowserRouter } from "react-router-dom";
import { ConfigProvider, theme } from "antd";
import viVN from "antd/locale/vi_VN";

import AppRouter from "./routes/AppRouter";
import { ThemeContext } from "./contexts/ThemeContext";
import { AuthProvider } from "./contexts/AuthContext";

function App() {
  const [mode, setMode] = useState(() => {
    return localStorage.getItem("math-ai-theme") || "light";
  });

  const handleChangeTheme = (newMode) => {
    setMode(newMode);
    localStorage.setItem("math-ai-theme", newMode);
  };

  return (
    <AuthProvider>
      <ThemeContext.Provider value={{ mode, handleChangeTheme }}>
        <ConfigProvider
          locale={viVN}
          theme={{
            algorithm:
              mode === "dark"
                ? theme.darkAlgorithm
                : theme.defaultAlgorithm,
            token: {
              colorPrimary: "#1677ff",
              borderRadius: 8,
              fontFamily: "Arial, sans-serif",
            },
          }}
        >
          <BrowserRouter>
            <div className={mode}>
              <AppRouter />
            </div>
          </BrowserRouter>
        </ConfigProvider>
      </ThemeContext.Provider>
    </AuthProvider>
  );
}

export default App;
