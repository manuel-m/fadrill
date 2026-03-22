import { BrowserRouter, Routes, Route, NavLink } from "react-router-dom";
import TasksList from "./features/tasks/components/tasksList.comp";
import UsersList from "./features/users/components/usersList.comp";

import "./App.css";

function App() {
  return (
    <BrowserRouter>
      <header>
        <h1>Dashboard</h1>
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
