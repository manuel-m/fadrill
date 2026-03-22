import { BrowserRouter, Routes, Route, NavLink } from "react-router-dom";
import { useAuth } from "./auth/AuthProvider";
import TasksList from "./features/tasks/components/tasksList.comp";
import UsersList from "./features/users/components/usersList.comp";

import "./App.css";

function App() {
  const { username, logout } = useAuth();

  return (
    <BrowserRouter>
      <header>
        <div className="header-row">
          <h1>Dashboard</h1>
          <div className="user-info">
            <span>{username}</span>
            <button className="logout-btn" onClick={logout}>Logout</button>
          </div>
        </div>
        <nav className="nav">
          <NavLink to="/" end>Tasks</NavLink>
          <NavLink to="/users">Users</NavLink>
        </nav>
      </header>
      <section>
        <Routes>
          <Route path="/" element={<TasksList />} />
          <Route path="/users" element={<UsersList />} />
        </Routes>
      </section>
    </BrowserRouter>
  );
}

export default App;
