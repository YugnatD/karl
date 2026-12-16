library ieee;
use ieee.std_logic_1164.all;
entity uart_tx is
  generic (DIV : positive := 868);                   -- 100 MHz / 115200
  port (clk : in std_logic; data : in std_logic_vector(7 downto 0); valid : in std_logic;
        ready : out std_logic; tx : out std_logic);
end entity;
architecture rtl of uart_tx is
  signal sh : std_logic_vector(9 downto 0) := (others => '1');
  signal cnt : natural range 0 to DIV - 1 := 0;
  signal n : natural range 0 to 10 := 0;
begin
  ready <= '1' when n = 0 else '0';
  tx <= sh(0);
  process (clk) begin
    if rising_edge(clk) then
      if n = 0 then
        if valid = '1' then sh <= '1' & data & '0'; n <= 10; cnt <= DIV - 1; end if;
      elsif cnt = 0 then cnt <= DIV - 1; sh <= '1' & sh(9 downto 1); n <= n - 1;
      else cnt <= cnt - 1; end if;
    end if;
  end process;
end architecture;
