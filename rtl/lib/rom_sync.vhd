library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use work.rom_pkg.all;
entity rom_sync is
  generic (T : int_array(0 to 1023));
  port (clk : in std_logic; a : in unsigned(9 downto 0); q : out signed(17 downto 0));
end entity;
architecture rtl of rom_sync is
  type mem_t is array (0 to 1023) of signed(17 downto 0);
  function init return mem_t is variable m : mem_t; begin for i in m'range loop m(i) := to_signed(T(i), 18); end loop; return m; end function;
  signal mem : mem_t := init;
begin
  process (clk) begin if rising_edge(clk) then q <= mem(to_integer(a)); end if; end process;
end architecture;
