#include "esurfing/state_store.hpp"
#include <fstream>
#include <iostream>
#include <unistd.h>
using namespace esurfing;
int main(){auto base=std::filesystem::temp_directory_path()/("state-paths-"+std::to_string(getpid()));
try{auto persistent=base/"persistent",health=base/"volatile";std::filesystem::create_directories(persistent);
std::ofstream(persistent/"device-state.json")<<"identity";
{StateStore store(persistent,health);store.write(Snapshot{},true,1234,5);
if(!std::filesystem::exists(health/"health.json")||std::filesystem::exists(persistent/"health.json"))throw std::runtime_error("health path");
bool locked=false;try{StateStore other(persistent,base/"other");}catch(...){locked=true;}if(!locked)throw std::runtime_error("persistent lock");}
std::filesystem::remove_all(health);if(!std::filesystem::exists(persistent/"device-state.json"))throw std::runtime_error("identity lost");
{StateStore legacy(persistent);legacy.write(Snapshot{},true,1234);if(!std::filesystem::exists(persistent/"health.json"))throw std::runtime_error("legacy path");}
std::filesystem::remove_all(base);std::cout<<"split health path, identity preservation, lock and legacy default passed\n";return 0;
}catch(const std::exception& e){std::filesystem::remove_all(base);std::cerr<<e.what();return 1;}}
