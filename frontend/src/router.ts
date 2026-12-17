import { useEffect, useState } from "react";

export type Route =
  | { page: "home" }
  | { page: "event"; id: string; tab: string }
  | { page: "find"; id: string };

export function parse(hash: string): Route {
  const parts = hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  if (parts[0] === "event" && parts[1]) return { page: "event", id: parts[1], tab: parts[2] ?? "plan" };
  if (parts[0] === "find" && parts[1]) return { page: "find", id: parts[1] };
  return { page: "home" };
}

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parse(window.location.hash));
  useEffect(() => {
    const onChange = () => {
      setRoute(parse(window.location.hash));
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return route;
}

export function go(path: string) {
  window.location.hash = path;
}

export function findUrl(eventId: string) {
  return `${window.location.origin}${window.location.pathname}#/find/${eventId}`;
}
