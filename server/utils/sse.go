// Hub Server-Sent Events: meneruskan kejadian ke semua dashboard yang terbuka
package utils

import "sync"

type Event struct {
	Name string
	Data any
}

type Hub struct {
	mu      sync.Mutex
	clients map[chan Event]struct{}
}

var SSE = &Hub{clients: map[chan Event]struct{}{}}

func (h *Hub) Subscribe() chan Event {
	ch := make(chan Event, 64)
	h.mu.Lock()
	h.clients[ch] = struct{}{}
	h.mu.Unlock()
	return ch
}

func (h *Hub) Unsubscribe(ch chan Event) {
	h.mu.Lock()
	delete(h.clients, ch)
	h.mu.Unlock()
}

// Kirim ke semua dashboard; dashboard yang lambat dilewati (tidak memblok)
func (h *Hub) Publish(name string, data any) {
	h.mu.Lock()
	defer h.mu.Unlock()
	for ch := range h.clients {
		// Sisakan tempat di antrian untuk kejadian jatuh: telemetri mengalah duluan
		if name == "telemetri" && len(ch) > cap(ch)/2 {
			continue
		}
		select {
		case ch <- Event{Name: name, Data: data}:
		default:
		}
	}
}
