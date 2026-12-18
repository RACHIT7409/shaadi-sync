import { useRoute } from "./router";
import Home from "./pages/Home";
import EventPage from "./pages/EventPage";
import FindPage from "./pages/FindPage";
import { ToastProvider } from "./components/Toasts";
import { AuthProvider, useAuth } from "./components/AuthProvider";
import { Mark } from "./components/Mark";

function TopBar() {
  const { enabled, user, signOut } = useAuth();
  return (
    <header className="topbar">
      <a href="#/" className="wordmark"><Mark /> <span>Baithak</span></a>
      <nav className="topnav">
        {(!enabled || user) && <a href="#/">Your events</a>}
        {enabled && user && (
          <span className="account">
            <span className="account-email" title={user.email}>{user.email}</span>
            <button className="btn btn-on-dark btn-sm" onClick={() => { signOut(); window.location.hash = "/"; }}>Sign out</button>
          </span>
        )}
      </nav>
    </header>
  );
}

function Shell() {
  const route = useRoute();
  if (route.page === "find") return <FindPage eventId={route.id} />;
  return (
    <div className="app">
      <TopBar />
      <main>
        {route.page === "event" ? <EventPage eventId={route.id} tab={route.tab} /> : <Home />}
      </main>
      <footer className="footer">
        Baithak runs on AWS Lambda, API Gateway, DynamoDB, S3, Cognito and Amplify. Built for WeMakeDevs Winter Hacks 2026. Photography: Pexels.
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <Shell />
      </AuthProvider>
    </ToastProvider>
  );
}
