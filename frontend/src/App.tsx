import { useRoute } from "./router";
import Home from "./pages/Home";
import EventPage from "./pages/EventPage";
import FindPage from "./pages/FindPage";
import { ToastProvider } from "./components/Toasts";
import { Mark } from "./components/Mark";

export default function App() {
  const route = useRoute();
  return (
    <ToastProvider>
      {route.page === "find" ? <FindPage eventId={route.id} /> : (
        <div className="app">
          <header className="topbar">
            <a href="#/" className="wordmark"><Mark /> <span>Baithak</span></a>
            <nav className="topnav">
              <a href="#/">Your events</a>
            </nav>
          </header>
          <main>
            {route.page === "event" ? <EventPage eventId={route.id} tab={route.tab} /> : <Home />}
          </main>
          <footer className="footer">
            Baithak runs on AWS Lambda, API Gateway, DynamoDB, S3 and Amplify. Built for WeMakeDevs Winter Hacks 2026.
          </footer>
        </div>
      )}
    </ToastProvider>
  );
}
