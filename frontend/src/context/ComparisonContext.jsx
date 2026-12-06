import { createContext, useContext, useEffect, useState } from "react";

const STORAGE_KEY = "driveease_compare_vehicles";
const ComparisonContext = createContext(null);

export function ComparisonProvider({ children }) {
  const [compareItems, setCompareItems] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });
  const [limitNotice, setLimitNotice] = useState("");

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(compareItems));
  }, [compareItems]);

  const isSelected = (vehicleId) => compareItems.some((item) => item.id === vehicleId);

  const toggleCompare = (vehicle) => {
    setLimitNotice("");
    if (isSelected(vehicle.id)) {
      setCompareItems((prev) => prev.filter((item) => item.id !== vehicle.id));
      return;
    }
    if (compareItems.length >= 3) {
      setLimitNotice("You can compare up to 3 vehicles at a time.");
      return;
    }
    setCompareItems((prev) => [
      ...prev,
      {
        id: vehicle.id,
        brand: vehicle.brand,
        model: vehicle.model,
        daily_rate: vehicle.daily_rate,
      },
    ]);
  };

  const removeCompare = (vehicleId) => {
    setLimitNotice("");
    setCompareItems((prev) => prev.filter((item) => item.id !== vehicleId));
  };

  const clearCompare = () => {
    setLimitNotice("");
    setCompareItems([]);
  };

  return (
    <ComparisonContext.Provider
      value={{
        compareItems,
        limitNotice,
        isSelected,
        toggleCompare,
        removeCompare,
        clearCompare,
      }}
    >
      {children}
    </ComparisonContext.Provider>
  );
}

export function useComparison() {
  const ctx = useContext(ComparisonContext);
  if (!ctx) {
    throw new Error("useComparison must be used within ComparisonProvider");
  }
  return ctx;
}
