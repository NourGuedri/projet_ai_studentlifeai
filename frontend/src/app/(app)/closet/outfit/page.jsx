"use client";
import LocationMap, { roundCoordinate } from "@/components/LocationMap";

import { Alert, Badge, Button, Card, EmptyState, Field, Loading, PageHeader, Select, btnClass } from "@/components/ui";
import { api } from "@/lib/api";
import { typeLabel } from "@/lib/labels";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

const GEO_ERRORS = {
  1: "Localisation refusée : autorisez-la dans votre navigateur, ou choisissez votre position sur la carte.",
  2: "Votre position est indisponible pour le moment : choisissez-la sur la carte ou saisissez une ville.",
  3: "La localisation a pris trop de temps : réessayez, ou choisissez votre position sur la carte.",
};

export default function OutfitPage() {
  const [coords, setCoords] = useState(null);          // position choisie { lat, lon } (jamais enregistrée)
  const [pending, setPending] = useState(null);        // position GPS approximative, à confirmer ou à préciser
  const [mapOpen, setMapOpen] = useState(false);
  const [locating, setLocating] = useState(false);
  const [geoMessage, setGeoMessage] = useState("");
  const [style, setStyle] = useState("");
  const [relaxed, setRelaxed] = useState(false);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async ({ seed, coords: c = coords, relaxed: r = relaxed } = {}) => {
    setLoading(true);
    setError("");
    const params = new URLSearchParams();
    if (c) { params.set("lat", String(c.lat)); params.set("lon", String(c.lon)); }   // sinon : ville du profil (ou Tunis)
    if (style) params.set("style", style);
    if (r) params.set("relaxed", "1");
    if (seed) params.set("seed", String(seed));
    try {
      setData(await api.get(`/closet/items/outfit/?${params}`));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [coords, style, relaxed]);

  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Position choisie : la carte disparaît, le lieu s'affiche en toutes lettres et la tenue est recalculée.
  function choose(c) {
    setCoords(c); setPending(null); setMapOpen(false); setGeoMessage("");
    load({ coords: c });
  }

  function useMyLocation() {
    setGeoMessage("");
    if (!navigator.geolocation) return setGeoMessage("Votre navigateur ne permet pas la localisation : cliquez sur la carte pour choisir votre position.");
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        const c = { lat: roundCoordinate(pos.coords.latitude), lon: roundCoordinate(pos.coords.longitude) };
        if (pos.coords.accuracy > 2000) {      // un ordinateur donne souvent une position approximative (Wi-Fi, adresse IP)
          setPending(c);
          setGeoMessage(`Localisation approximative (environ ${Math.max(1, Math.round(pos.coords.accuracy / 1000))} km) : cliquez sur la carte pour la préciser, ou validez-la telle quelle.`);
        } else choose(c);
      },
      (err) => { setLocating(false); setGeoMessage(GEO_ERRORS[err.code] || GEO_ERRORS[2]); },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 },
    );
  }

  function resetPosition() { setCoords(null); setPending(null); setMapOpen(false); load({ coords: null }); }
  function changeStyle(value) { setStyle(value); setRelaxed(false); }

  const weather = data?.weather;
  const styleBlocked = data?.strict && data.style_gaps?.length > 0;
  const place = weather ? [weather.city, weather.country].filter(Boolean).join(", ") : "";
  const placeText = loading && coords ? "Recherche de la position…"
    : place === "Ma position" && coords ? `Ma position (${coords.lat}, ${coords.lon})` : place || "…";
  return (
    <>
      <PageHeader title="Tenue du jour" subtitle="Une suggestion composée à partir de votre dressing, de la météo du jour et du style choisi." />

      <Card className="mb-6">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <div className="min-w-[200px] flex-1">
            <p className="text-sm font-medium text-slate-700">Position</p>
            <p className="text-lg font-semibold" aria-live="polite">{placeText}</p>
            {!coords && weather && <p className="text-xs text-slate-500">Ville de votre profil (ou Tunis par défaut)</p>}
          </div>
          <div className="flex gap-2">
            <Button variant="secondary" size="sm" onClick={() => setMapOpen((v) => !v)}>
              {mapOpen ? "Fermer la carte" : coords ? "Changer de position" : "Ma position"}
            </Button>
            {coords && <Button variant="ghost" size="sm" onClick={resetPosition}>Revenir à ma ville</Button>}
          </div>
        </div>

        {mapOpen && (
          <div className="mt-4">
            <LocationMap value={pending || coords} center={weather ? { lat: weather.latitude, lon: weather.longitude } : null} onChange={choose} />
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <Button variant="secondary" size="sm" loading={locating} onClick={useMyLocation}>Utiliser ma localisation</Button>
              {pending && <Button size="sm" onClick={() => choose(pending)}>Valider cette position</Button>}
              <p className="text-xs text-slate-500">
                Cliquez sur la carte pour choisir votre position. Elle est arrondie (environ 100 m) pour la météo et n'est pas enregistrée.
              </p>
            </div>
            {geoMessage && <div className="mt-3"><Alert tone={pending ? "info" : "error"}>{geoMessage}</Alert></div>}
          </div>
        )}

        <form onSubmit={(e) => { e.preventDefault(); load(); }} className="mt-4 grid gap-4 border-t border-brand-100 pt-4 sm:grid-cols-[200px_auto] sm:items-end">
          <Field label="Style">
            <Select value={style} onChange={(e) => changeStyle(e.target.value)}>
              <option value="">Peu importe</option>
              <option>Casual</option><option>Formel</option><option>Sport</option>
            </Select>
          </Field>
          <div className="flex gap-2">
            <Button type="submit" loading={loading}>Voir la tenue</Button>
            <Button variant="secondary" disabled={loading || !data?.items.length} onClick={() => load({ seed: Date.now() })}>Autre suggestion</Button>
          </div>
        </form>
      </Card>

      <Alert>{error}</Alert>
      {loading && !data && <Loading />}

      {data && (
        <div className={loading ? "opacity-60 transition-opacity" : "transition-opacity"}>
          <Card className="mb-6 flex flex-wrap items-center gap-x-8 gap-y-2">
            <div>
              <p className="text-4xl font-bold">{weather.temp}°C</p>
              <p className="text-sm text-slate-600">Ressenti {weather.feels_like}°C</p>
            </div>
            <div>
              <p className="font-medium">{weather.city}{weather.country && `, ${weather.country}`}</p>
              <p className="text-sm text-slate-600">{weather.description}</p>
              {weather.temp_min != null && weather.temp_max != null && (
                <p className="text-sm text-slate-600">Aujourd'hui : {weather.temp_min}° à {weather.temp_max}°</p>
              )}
            </div>
            {weather.rain && <Badge tone="blue">Pluie / précipitations</Badge>}
            {!weather.rain && weather.rain_probability >= 30 && <Badge tone="blue">Pluie possible : {weather.rain_probability} %</Badge>}
          </Card>

          {styleBlocked && (
            <div className="mb-6">
              <Alert tone="info">
                Votre dressing n'a pas assez de pièces de style {data.style} pour composer toute la tenue.
              </Alert>
              <div className="mt-2">
                <Button variant="secondary" size="sm" onClick={() => { setRelaxed(true); load({ relaxed: true }); }}>
                  Autoriser les autres styles
                </Button>
              </div>
            </div>
          )}

          {data.items.length === 0 ? (
            <EmptyState title="Pas encore de tenue à proposer"
              text={styleBlocked ? "Aucune pièce de ce style : ajoutez-en, ou autorisez les autres styles."
                : "Ajoutez des vêtements à votre dressing (haut, bas, chaussures…) pour recevoir une suggestion."}
              action={<Link href="/closet" className={btnClass("primary")}>Ouvrir mon dressing</Link>} />
          ) : (
            <>
              <div className="mb-3 flex flex-wrap items-center gap-2">
                <h2 className="text-lg font-semibold">Ma suggestion</h2>
                <Badge tone="slate">Suggestion automatique</Badge>
                {data.style && <Badge tone="blue">Style {data.style}{data.strict ? "" : " (non imposé)"}</Badge>}
              </div>
              <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4 lg:grid-cols-4">
                {data.items.map((item) => (
                  <li key={item.id}>
                    <Card className="overflow-hidden !p-0">
                      <img src={item.image} alt={`${typeLabel(item.item_type)} ${item.color.toLowerCase()}`}
                        className="aspect-square w-full bg-brand-50 object-cover" />
                      <div className="p-3">
                        <p className="truncate font-medium">{item.name || typeLabel(item.item_type)}</p>
                        <p className="text-sm text-slate-600">{item.color} · {item.style}</p>
                      </div>
                    </Card>
                  </li>
                ))}
              </ul>
              
            </>
          )}

          {data.advice.length > 0 && (
            <ul className="mt-5 space-y-1.5 text-sm text-slate-700">
              {data.advice.map((a) => <li key={a}>• {a}</li>)}
            </ul>
          )}
          {data.missing.length > 0 && (
            <div className="mt-5 space-y-2">
              {data.missing.map((m) => <Alert key={m} tone="info">{m}</Alert>)}
            </div>
          )}
          <p className="mt-6 text-xs text-slate-500">Cette tenue est une suggestion : vous restez libre de choisir autre chose.</p>
        </div>
      )}
    </>
  );
}
