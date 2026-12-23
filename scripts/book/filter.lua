-- Pandoc filter: write what the site's Markdown pipeline expects.
-- Math uses $$...$$ (inline too); emphasis is raw HTML because CommonMark does
-- not close ** or * between a bracket and a following Korean particle.
local function raw(s) return pandoc.RawInline('html', s) end

function Math(m)
  if m.mathtype == 'InlineMath' then
    return raw('$$' .. m.text:gsub('%s+', ' ') .. '$$')
  end
end

local function wrap(tag)
  return function(el)
    local r = pandoc.List({ raw('<' .. tag .. '>') })
    r:extend(el.content)
    r:insert(raw('</' .. tag .. '>'))
    return r
  end
end
Strong = wrap('strong')
Emph = wrap('em')

-- Display math becomes its own block.
function Para(p)
  local out, cur = pandoc.List(), pandoc.List()
  local function flush()
    while #cur > 0 and (cur[1].t == 'Space' or cur[1].t == 'SoftBreak') do cur:remove(1) end
    while #cur > 0 and (cur[#cur].t == 'Space' or cur[#cur].t == 'SoftBreak') do cur:remove(#cur) end
    if #cur > 0 then out:insert(pandoc.Para(cur)) end
    cur = pandoc.List()
  end
  for _, il in ipairs(p.content) do
    if il.t == 'Math' and il.mathtype == 'DisplayMath' then
      flush()
      local text = il.text:gsub('^%s+', ''):gsub('%s+$', '')
      out:insert(pandoc.RawBlock('html', '$$\n' .. text .. '\n$$'))
    else
      cur:insert(il)
    end
  end
  flush()
  return out
end

function DefinitionList(d)
  local out = pandoc.List({ pandoc.RawBlock('html', '<dl>') })
  for _, item in ipairs(d.content) do
    out:insert(pandoc.RawBlock('html', '<dt>'))
    out:insert(pandoc.Para(item[1]))
    out:insert(pandoc.RawBlock('html', '</dt>\n<dd>'))
    for _, def in ipairs(item[2]) do out:extend(def) end
    out:insert(pandoc.RawBlock('html', '</dd>'))
  end
  out:insert(pandoc.RawBlock('html', '</dl>'))
  return out
end
-- Bottom-up order matters: Para must see Math nodes that are still display math.
