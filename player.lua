-- ComputerCraft playlist player for YouTube Music / SoundCloud via bridge service.
-- Usage: playlist <playlist_url>

local speaker = peripheral.find("speaker")
if not speaker then
  error("Speaker peripheral not found")
end

local dfpwm = require("cc.audio.dfpwm")

local BRIDGE_BASE = settings.get("playlist.bridge") or "http://127.0.0.1:8080"
local USER_AGENT = "CCPlaylistPlayer/1.0"

local function urlencode(str)
  return (str:gsub("([^%w%-%_%.%~])", function(c)
    return string.format("%%%02X", string.byte(c))
  end))
end

local function request_json(url)
  local headers = {
    ["User-Agent"] = USER_AGENT,
    ["Accept"] = "application/json",
  }

  local response = http.get(url, headers)
  if not response then
    return nil, "HTTP request failed: " .. url
  end

  local text = response.readAll()
  response.close()

  local ok, data = pcall(textutils.unserializeJSON, text)
  if not ok or type(data) ~= "table" then
    return nil, "Invalid JSON from bridge"
  end

  if data.error then
    return nil, tostring(data.error)
  end

  return data
end

local function resolve_playlist(playlist_url)
  local url = BRIDGE_BASE .. "/resolve?url=" .. urlencode(playlist_url)
  local data, err = request_json(url)
  if not data then
    return nil, err
  end

  if type(data.tracks) ~= "table" or #data.tracks == 0 then
    return nil, "Playlist is empty or unsupported"
  end

  return data
end

local function play_track(track)
  local stream_url = BRIDGE_BASE .. "/stream/" .. track.id
  print(("Now playing: %s"):format(track.title or track.id))

  local response = http.get(stream_url, {
    ["User-Agent"] = USER_AGENT,
    ["Accept"] = "application/octet-stream",
  }, true)

  if not response then
    print("Cannot open stream: " .. tostring(track.title or track.id))
    return false
  end

  local decoder = dfpwm.make_decoder()

  while true do
    local chunk = response.read(16 * 1024)
    if not chunk then break end

    local pcm = decoder(chunk)
    while not speaker.playAudio(pcm) do
      os.pullEvent("speaker_audio_empty")
    end
  end

  response.close()
  return true
end

local function main(args)
  if #args < 1 then
    print("Usage: playlist <youtube_music_or_soundcloud_playlist_url>")
    return
  end

  if not http then
    error("HTTP API is disabled. Enable it in ComputerCraft config")
  end

  local playlist_url = args[1]
  print("Resolving playlist...")
  local playlist, err = resolve_playlist(playlist_url)
  if not playlist then
    error("Failed to resolve playlist: " .. err)
  end

  print(("Playlist: %s (%d tracks)"):format(playlist.title or "Unknown", #playlist.tracks))

  for i, track in ipairs(playlist.tracks) do
    print(("[%d/%d]"):format(i, #playlist.tracks))
    play_track(track)
  end

  print("Done")
end

main({...})
