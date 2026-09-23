import { createContext, useContext, useEffect, useState } from "react";
import api, { supabase } from "../api/axios";
const AuthContext = createContext(undefined);
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null),
    [session, setSession] = useState(null),
    [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true),
    [error, setError] = useState(null);
  useEffect(() => {
    if (!supabase) {
      setLoading(false);
      return;
    }
    let active = true;
    const apply = (next) => {
      if (active) {
        setSession(next);
        setUser(next?.user ?? null);
        setLoading(false);
      }
    };
    supabase.auth.getSession().then(({ data, error }) => {
      if (error && active) setError(error.message);
      apply(data.session);
    });
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, next) => apply(next));
    return () => {
      active = false;
      subscription.unsubscribe();
    };
  }, []);
  useEffect(() => {
    let active = true;
    setProfile(null);
    setError(null);
    if (user)
      api
        .get("/api/me")
        .then((r) => {
          if (active) setProfile(r.data);
        })
        .catch((e) => {
          if (active)
            setError(
              e.response?.data?.detail ||
                "Cannot load account permissions. Please retry.",
            );
        });
    return () => {
      active = false;
    };
  }, [user?.id]);
  const signIn = async (email, password) => {
    if (!supabase)
      return { error: { message: "Configure Supabase to sign in." } };
    try {
      return await supabase.auth.signInWithPassword({ email, password });
    } catch {
      return { error: { message: "Unable to reach sign-in. Check your connection and try again." } };
    }
  };
  const signOut = async () => {
    if (supabase) await supabase.auth.signOut();
    setUser(null);
    setSession(null);
    setProfile(null);
  };
  return (
    <AuthContext.Provider
      value={{
        user,
        session,
        profile,
        role: profile?.role,
        loading,
        error,
        signIn,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth requires AuthProvider");
  return value;
}
