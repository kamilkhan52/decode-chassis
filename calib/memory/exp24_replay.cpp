#include <iomanip>
#include <iostream>
#include <memory>
#include <stdexcept>

#include "ramulator/base/config.h"
#include "ramulator/base/factory.h"
#include "ramulator/frontend/i_frontend.h"
#include "ramulator/memory_system/i_memory_system.h"

int main(int argc, char** argv) {
  try {
    if (argc != 2) {
      throw std::runtime_error("Usage: exp24_replay <generated config.json>");
    }
    const auto config = Ramulator::Config::parse_config_file(argv[1]);
    std::unique_ptr<Ramulator::IFrontEnd> frontend(Ramulator::Factory::create_frontend(config));
    std::unique_ptr<Ramulator::IMemorySystem> memory(Ramulator::Factory::create_memory_system(config));
    frontend->connect_memory_system(memory.get());
    memory->connect_frontend(frontend.get());

    const int source_ticks = frontend->get_clock_ratio();
    if (source_ticks <= 0 || memory->get_clock_ratio() != 1) {
      throw std::runtime_error("Expected multiple source ticks per DRAM clock");
    }
    int cycles = 0;
    while (!frontend->is_finished()) {
      for (int tick = 0; tick < source_ticks && !frontend->is_finished(); ++tick) {
        frontend->tick();
      }
      if (++cycles > 4000000) {
        throw std::runtime_error("Trace did not finish within four million DRAM cycles");
      }
      memory->tick();
    }
    frontend->finalize();
    memory->finalize();
    const auto stats = memory->collect_stats();
    std::cout << std::setprecision(10)
              << "{\"cycles\":" << cycles
              << ",\"tck_ns\":" << memory->get_tCK()
              << ",\"transaction_bytes\":" << memory->get_tx_bytes()
              << ",\"accepted_reads\":" << stats["total_num_read_requests"].as<int>()
              << ",\"accepted_writes\":" << stats["total_num_write_requests"].as<int>()
              << "}\n";
  } catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
