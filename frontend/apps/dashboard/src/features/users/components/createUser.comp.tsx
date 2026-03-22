import { useState } from "react";
import type { Role } from "../../../api/generated/types/Role.ts";
import { roleEnum } from "../../../api/generated/types/Role.ts";
import styles from "./createUser.module.css";

interface CreateUserProps {
  onSubmit: (user: { username: string; email: string; role: Role; profile: { full_name: string } }) => void;
  isPending: boolean;
  error: string | null;
}

export default function CreateUser({ onSubmit, isPending, error }: CreateUserProps) {
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<Role>(roleEnum.operator);

  function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const trimmedUsername = username.trim();
    const trimmedEmail = email.trim();
    const trimmedFullName = fullName.trim();
    if (!trimmedUsername || !trimmedEmail || !trimmedFullName) return;
    onSubmit({
      username: trimmedUsername,
      email: trimmedEmail,
      role,
      profile: { full_name: trimmedFullName },
    });
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit}>
      <div className={styles.field}>
        <label htmlFor="user-username">Username</label>
        <input
          id="user-username"
          type="text"
          required
          minLength={1}
          maxLength={50}
          value={username}
          onChange={(e) => setUsername(e.target.value)}
        />
      </div>
      <div className={styles.field}>
        <label htmlFor="user-fullname">Full Name</label>
        <input
          id="user-fullname"
          type="text"
          required
          minLength={1}
          maxLength={100}
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
        />
      </div>
      <div className={styles.field}>
        <label htmlFor="user-email">Email</label>
        <input
          id="user-email"
          type="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
      </div>
      <div className={styles.field}>
        <label htmlFor="user-role">Role</label>
        <select
          id="user-role"
          required
          value={role}
          onChange={(e) => setRole(e.target.value as Role)}
        >
          {Object.values(roleEnum).map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
      </div>
      <button className={styles.submitBtn} type="submit" disabled={isPending || !username.trim() || !email.trim() || !fullName.trim()}>
        {isPending ? "Adding..." : "Add User"}
      </button>
      {error && <p className={styles.error}>{error}</p>}
    </form>
  );
}
