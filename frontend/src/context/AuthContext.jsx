import { createContext, useContext, useState, useEffect } from "react";
import { supabase } from "../api/axios";

const AuthContext = createContext(undefined);

const DEMO_USER = {
  id: "demo-user-001",
  email: "admin@sentinel.edu",
  user_metadata: { role: "admin" },
};

export function AuthProvider({ children }) {
  const [user, setUser] = useState(DEMO_USER);
  const [session, setSession] = useState({ access_token: "scaffold-demo-token" });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!supabase) return;
    supabase.auth.getSession().then(({ data: { session: existingSession } }) => {
      if (existingSession) {
        setSession(existingSession);
        setUser(existingSession.user);
      }
    });

    const { data: { subscription } } = supabase.auth.onAuthStateChange(
      (_event, newSession) => {
        if (newSession) {
          setSession(newSession);
          setUser(newSession.user);
        }
      }
    );
    return () => subscription.unsubscribe();
  }, []);

  const signIn = async (email, password) => {
    if (!supabase) {
      setUser({ ...DEMO_USER, email });
      return { error: null };
    }
    const { error } = await supabase.auth.signInWithPassword({ email, password });
    return { error };
  };

  const signOut = async () => {
    if (supabase) await supabase.auth.signOut();
    setUser(DEMO_USER);
  };

  const role = user?.user_metadata?.role || "admin";

  return (
    <AuthContext.Provider value={{ user, session, role, loading, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
