from pathlib import Path
import sys


project = Path(sys.argv[1])
asset = project / "app/src/main/assets/index.html"
gradle = project / "app/build.gradle"
page = asset.read_text(encoding="utf-8")
build = gradle.read_text(encoding="utf-8")


def replace(text, old, new, count=1):
    actual = text.count(old)
    if actual != count:
        raise SystemExit(f"Expected {count} occurrences, got {actual}: {old[:100]}")
    return text.replace(old, new)


def stats(items, class_name):
    values = []
    for ident, label, value in items:
        values.append(f'<div><dt>{label}</dt><dd id="{ident}">{value}</dd></div>')
    return f'<dl class="month-metrics {class_name}">' + "".join(values) + '</dl>'


summary = """<section class="panel compact-month-summary" aria-label="本月汇总">
<div class="compact-summary-header"><b id="personNameLabel">成员</b><span class="badge" id="cycleLabel">当前工资周期</span></div>
<div class="compact-day-total">出勤折算 <b id="sDays">0天</b></div>
""" + stats([
    ("sWorkHours", "上班", "0 小时"),
    ("sOvertimeHours", "加班", "0 小时"),
    ("sMonthHours", "总工时", "0 小时"),
], "month-hours") + stats([
    ("sTotal", "应得工资", "¥0"),
    ("sPaid", "已发工资", "¥0"),
    ("sDue", "待发工资", "¥0"),
], "month-pay") + "</section>\n"

toolbar = """<div class="compact-month-toolbar" id="personMonthToolbar">
<button class="light smallbtn" id="multiSelectBtn" onclick="toggleCalendarMultiSelect()">多选日期</button>
<button class="smallbtn" id="batchAllBtn" style="display:none" onclick="selectAllCalendarDays()">全选本月</button>
<button class="smallbtn" id="batchNextBtn" style="display:none" onclick="batchEditSelected()">下一步</button>
<button class="red smallbtn" id="batchDeleteBtn" style="display:none" onclick="batchDeleteSelected()">批量删除</button>
<button class="light month-single-action" onclick="openPayments()">工资发放</button>
<button class="month-single-action" onclick="exportSinglePerson(activeId)">导出考勤</button>
</div><div class="hint" id="calendarHint" aria-live="polite" hidden></div>"""

person_start = page.index('<div class="screen" id="personScreen">')
person_end = page.index('<div class="screen" id="editor">', person_start)
person = page[person_start:person_end]
old_summary_start = person.index('<div class="panel">')
calendar_start = person.index('<div class="panel"><div class="monthbar">')
person = person[:old_summary_start] + summary + person[calendar_start:]
person = replace(person, '<div class="panel"><div class="monthbar">', '<section class="panel compact-month-calendar" aria-label="考勤日历"><div class="monthbar">')
bottom = person.index('<div class="row" style="justify-content:flex-end;gap:7px;margin-top:8px">')
person = person[:bottom] + toolbar + "</section></div></div>\n"
page = page[:person_start] + person + page[person_end:]

page = replace(page,
    "${calendarMultiSelect && chosen ? ' ✓' : ''}</span>",
    "</span>` +\n      (record?.note ? '<span class=\"compact-day-note\" aria-hidden=\"true\"></span>' : '') +\n      `")
page = replace(page,
    "(label ? `<span class=\"tag\">${label}</span>` : '') +\n      (hours === null ? '' : `<span class=\"dayhours\">${esc(hours)}h</span>`) +",
    "(label ? `<span class=\"tag\">${work ? esc(hours) + 'h' : label}</span>` : '') +")
page = replace(page, 'class="dayhours">+${esc(overtime)}h', 'class="dayhours">${work ? \'+\' : \x27\x27}${esc(overtime)}h')
page = replace(page, " +\n      (record?.note ? '<span class=\"daynote\">备注</span>' : '') + '</button>'",
    " + '</button>'")
page = replace(page, """  $('calendarHint').textContent = calendarMultiSelect
    ? '已选择 ' + selectionCount + ' 天；点击日期可以取消或继续选择'
    : '点日期查看或编辑工时和备注';""",
    """  $('personMonthToolbar').classList.toggle('is-selecting', calendarMultiSelect);
  $('calendarHint').hidden = !calendarMultiSelect;
  $('calendarHint').textContent = calendarMultiSelect ? '已选 ' + selectionCount + ' 天' : '';""")
page = replace(page, "$('multiSelectBtn').parentElement.style.display='flex';$('calendarHint').style.display='block';", "")

compact_css = """
#personScreen {
  --compact-cell: max(44px, calc(48px * var(--app-font-scale, 1)));
  --compact-label: max(11px, calc(12px * var(--app-font-scale, 1)));
}
#personScreen .screenhead {
  padding-block: calc(4px + env(safe-area-inset-top, 0px)) 4px;
}
#personScreen .content { padding-block: 6px; }
#personScreen .compact-month-summary, #personScreen .compact-month-calendar {
  padding: 9px 10px;
  margin-bottom: 6px;
}
#personScreen .compact-summary-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 5px 10px;
}
#personScreen .compact-summary-header b {
  font-size: var(--ui-heading);
  overflow-wrap: anywhere;
  min-width: 0;
}
#personScreen .compact-summary-header .badge {
  white-space: nowrap;
  flex-shrink: 0;
}
#personScreen .compact-day-total {
  font-size: var(--compact-label);
  color: var(--muted);
  margin: 0 0 4px;
}
#personScreen .compact-day-total b { color: var(--ink); margin-inline-start: 3px; }
#personScreen .month-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin: 4px 0 0;
  background: #f1f6f3;
  padding: 5px 0;
  border-radius: 9px;
}
#personScreen .month-metrics > div { min-width: 0; padding-inline: 6px; }
#personScreen .month-metrics > div + div { border-inline-start: 1px solid var(--line); }
#personScreen .month-metrics dt {
  color: var(--muted);
  font-size: var(--compact-label);
  line-height: 1.2;
}
#personScreen .month-metrics dd {
  color: var(--ink);
  font-size: calc(15px * var(--app-font-scale, 1));
  font-weight: 750;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
  line-height: 1.25;
  margin: 2px 0 0;
}
#personScreen #sOvertimeHours { color: #a62c22; }
#personScreen #sMonthHours { color: var(--g); }
#personScreen .monthbar { margin: 0 0 3px; gap: 6px; }
#personScreen .monthbar button { min-height: 44px; padding: 3px 7px; white-space: nowrap; }
#personScreen #monthTitle { font-size: var(--ui-heading); padding: 4px 2px; }
#personScreen .week {
  grid-auto-rows: auto;
  gap: 2px;
  padding: 0;
  margin: 0 0 3px;
}
#personScreen .week div { padding: 1px 0; font-size: var(--compact-label); }
#personScreen .calendar { grid-auto-rows: var(--compact-cell); gap: 2px; }
#personScreen .calendar .day {
  height: var(--compact-cell);
  min-height: 0;
  max-height: none;
  position: relative;
  justify-content: flex-start;
  padding: 3px 1px 2px;
  gap: 1px;
}
#personScreen .calendar .day .num {
  font-size: calc(14px * var(--app-font-scale, 1));
  line-height: 1.18;
}
#personScreen .calendar .day .tag,
#personScreen .calendar .day .dayhours {
  font-size: calc(11px * var(--app-font-scale, 1));
  line-height: 1.1;
}
#personScreen .calendar .compact-day-note {
  background: #344d65;
  border-radius: 50%;
  width: 5px;
  height: 5px;
  position: absolute;
  inset: 4px 3px auto auto;
}
#personScreen .compact-month-toolbar {
  margin-top: 6px;
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}
#personScreen .compact-month-toolbar button {
  flex: 1 1 auto;
  font-size: var(--ui-caption);
  min-height: 44px;
  padding: 4px 5px;
}
#personScreen .compact-month-toolbar.is-selecting .month-single-action,
#personScreen #calendarHint[hidden] { display: none !important; }
#personScreen #calendarHint { margin: 3px 0 0; }
"""
page = replace(page, "</head>", '<style id="person-calendar-compact-109">\n' + compact_css + '\n</style>\n</head>')
page = replace(page, "1.7.108", "1.7.109", 3)
page = replace(page, "本版优化：字体与小屏布局、考勤编辑、历史详情和云备份恢复。",
               "本版优化：个人考勤汇总、月历和底部操作更紧凑。")
build = replace(build, "versionName '1.7.108'", "versionName '1.7.109'")
build = replace(build, "versionCode 118", "versionCode 119")
asset.write_text(page, encoding="utf-8")
gradle.write_text(build, encoding="utf-8")
