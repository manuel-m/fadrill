import { useState } from "react";
import styles from "./createUser.module.css";

interface CreateUserProps {
  onSubmit: (user: { username: string; email: string; profile: { full_name: string } }) => void;
  isPending: boolean;
  error: string | null;
}

export default function CreateUser({ onSubmit, isPending, error }: CreateUserProps) {
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");

  function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const trimmedUsername = username.trim();
    const trimmedEmail = email.trim();
    const trimmedFullName = fullName.trim();
    if (!trimmedUsername || !trimmedEmail || !trimmedFullName) return;
    onSubmit({
      username: trimmedUsername,
      email: trimmedEmail,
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
      <button className={styles.submitBtn} type="submit" disabled={isPending || !username.trim() || !email.trim() || !fullName.trim()}>
        {isPending ? "Adding..." : "Add User"}
      </button>
      {error && <p className={styles.error}>{error}</p>}
    </form>
  );
}
