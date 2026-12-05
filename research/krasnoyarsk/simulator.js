(() => {
  const c = globalThis.krasnoyarskCatalog;
  const segments = {
    south: { name: "Красноярск → Лесосибирск", km: 375, source: "enisey" },
    central: { name: "Лесосибирск → Бор", km: 514, source: "enisey" },
    "to-turukhansk": { name: "Бор → Туруханск", km: 561, source: "enisey" },
    "to-igarka": { name: "Туруханск → Игарка", km: 298, source: "enisey" },
    "to-dudinka": { name: "Игарка → Дудинка", km: 241, calendar: ["06-15", "10-04"], depth: 350, source: "plan", partial: true },
    "lower-1": { name: "Устье Нижней Тунгуски → Ногинск", km: 290, calendar: ["06-05", "07-05"], depth: 290, stage: true, source: "plan" },
    "lower-2": { name: "Ногинск → Тура", km: 577, calendar: ["06-05", "07-05"], depth: 270, stage: true, source: "plan" },
    "kara-dikson": { name: "Карское море → район Диксона", km: 520, sea: true, source: "aari", estimated: true },
    "dikson-estuary": { name: "Район Диксона → Караул (залив и устье)", km: 501, sea: true, source: "enisey", estimated: true },
    "dudinka-karaul": { name: "Караул → Дудинка (низовья Енисея)", km: 178, source: "enisey" },
  };
  const upriver = ["south", "central", "to-turukhansk"];
  const routes = {
    sea: { label: "СМП → Дудинка", starts: ["northKara"], end: "Дудинка", legs: ["kara-dikson", "dikson-estuary", "dudinka-karaul"], date: "2026-07-15" },
    river: { label: "Енисей → Дудинка", starts: ["krasnoyarsk", "lesosibirsk"], end: "Дудинка", legs: [...upriver, "to-igarka", "to-dudinka"], date: "2026-06-18" },
    tura: { label: "Енисей → Тура", starts: ["krasnoyarsk", "lesosibirsk", "turukhansk"], end: "Тура", legs: [...upriver, "lower-1", "lower-2"], date: "2026-06-17" },
  };
  const day = 86_400_000;
  const date = value => new Date(value).toISOString().slice(0, 10);
  const at = (monthDay, year) => Date.parse(year + "-" + monthDay);

  function simulate(input) {
    const route = routes[input.route];
    const start = Date.parse(input.depart);
    if (!route || !route.starts.includes(input.origin) || !Number.isFinite(start) || input.speed <= 0) return null;
    const legs = route.legs.slice(input.origin === "lesosibirsk" ? 1 : input.origin === "turukhansk" ? 3 : 0);
    let time = start;
    let stopped = false;
    const steps = [];
    for (const id of legs) {
      const segment = segments[id];
      const isFirstSea = id === "kara-dikson";
      const wait = isFirstSea && input.ice === "escort" ? input.wait * day : 0;
      const departure = time + wait;
      const arrival = departure + segment.km / (input.speed * 24) * day;
      const year = date(departure).slice(0, 4);
      let level = "review";
      let reason = "Нет ряда фактических глубин для проверки этого участка.";
      if (segment.sea) {
        level = input.ice === "blocked" ? "stop" : "review";
        reason = input.ice === "blocked"
          ? "По условиям сценария проход по льду не согласован."
          : input.ice === "escort"
            ? `Проводка задана как доступная; ожидание на этом этапе — ${wait / day} дн. Разрешение проверяется отдельно.`
            : "В сценарии открытая вода. Проверить разрешение, ледовые сведения и допуск судна.";
      }
      if (segment.calendar) {
        const depth = segment.depth + (segment.stage ? input.depthChange : 0);
        const draft = id.startsWith("lower") ? input.branchDraft : input.draft;
        const margin = depth - draft - input.clearance;
        if (departure < at(segment.calendar[0], year) || arrival >= at(segment.calendar[1], year) + day) {
          level = "stop";
          reason = "Проход выходит за график работы навигационных знаков 2026 года, применённый в сценарии.";
        } else if (margin < 0 && !segment.partial) {
          level = "stop";
          reason = `При условной глубине ${depth} см и осадке ${draft} см не хватает ${-margin} см до заданного запаса.`;
        } else if (segment.partial) {
          level = "review";
          reason = `Плановые 350 см относятся к участку Большой Медвежий — Дудинка. По этому ориентиру запас ${margin} см. Нужны актуальные промеры и границы участка.`;
        } else {
          level = "pass";
          reason = `Условная глубина ${depth} см, осадка ${draft} см. После вычета запаса остаётся ${margin} см.`;
        }
      }
      if (stopped) {
        steps.push({ id, name: segment.name, level: "pending", reason: "Рейс остановлен на предыдущем участке.", source: segment.source });
        continue;
      }
      steps.push({ id, name: segment.name, level, reason, source: segment.source, from: date(departure), to: date(arrival), arrival });
      stopped = level === "stop";
      time = arrival;
    }

    if (!stopped && route.end === "Дудинка") {
      const level = input.port === "open" ? "review" : "stop";
      steps.push({ name: "Приём в Дудинке", level, from: date(time), to: date(time),
        reason: input.port === "open"
          ? "Причал задан как доступный. Фактический режим уточняется по распоряжениям порта."
          : "По условиям сценария нужный причал недоступен.", source: "dudinka", arrival: time });
      stopped = level === "stop";
    }
    return {
      steps, stopped, review: steps.some(step => step.level === "review"),
      km: legs.reduce((total, id) => total + segments[id].km, 0),
      end: stopped ? null : date(time),
      onTime: !stopped && date(time) <= input.deadline,
      days: (time - start) / day,
    };
  }

  function findWindows(input) {
    const days = [];
    const sourceDate = Date.parse("2026-01-01");
    for (let offset = 0; offset < 365; offset++) {
      const depart = date(sourceDate + offset * day);
      const result = simulate({ ...input, depart });
      if (result?.onTime) days.push(depart);
    }
    return days.reduce((ranges, value, index) => {
      if (index && Date.parse(value) === Date.parse(days[index - 1]) + day) ranges.at(-1)[1] = value;
      else ranges.push([value, value]);
      return ranges;
    }, []);
  }

  c.simulator = { simulate, findWindows, routes, segments };
})();
